#!/usr/bin/env python3
"""Private speech evidence helper for LeHari IG. Never publishes or uses credentials."""
import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

HOME = Path.home()
MODEL_FILES = ("model.bin", "config.json", "tokenizer.json")
MEDIA_SUFFIXES = {".mp4", ".mov", ".webm", ".mkv", ".m4a", ".mp3", ".wav", ".aiff", ".aif", ".aac", ".flac", ".ogg", ".opus"}


def canonicalize(url):
    p = urlsplit(url.strip())
    if p.scheme != "https" or p.netloc.lower() not in {"instagram.com", "www.instagram.com", "m.instagram.com"}:
        raise ValueError("Use a direct HTTPS Instagram Reel or post link.")
    parts = p.path.strip("/").split("/")
    if len(parts) == 3 and re.fullmatch(r"[A-Za-z0-9_.]{1,30}", parts[0]):
        parts = parts[1:]
    if len(parts) != 2 or parts[0] not in {"reel", "p", "tv", "reels"} or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", parts[1]):
        raise ValueError("Provide the direct link to one Instagram Reel or post, not a profile or redirect.")
    kind = "reel" if parts[0] == "reels" else parts[0]
    return f"https://www.instagram.com/{kind}/{parts[1]}/"


def model_usable(path):
    return path.is_dir() and all((path / name).is_file() for name in MODEL_FILES) and any((path / f"vocabulary.{ext}").is_file() for ext in ("txt", "json"))


def find_model(explicit=None):
    path = explicit or os.environ.get("LEHARI_WHISPER_MODEL")
    if path:
        result = Path(path).expanduser().resolve()
        if not model_usable(result):
            raise ValueError("The selected local Whisper model is incomplete or missing.")
        return result
    cache = HOME / ".cache"
    candidates = [cache / "lehari-reels/faster-whisper-tiny"]
    candidates += sorted((cache / "huggingface/hub").glob("models--deepdml--faster-whisper-large-v3-turbo-ct2/snapshots/*"))
    return next((p for p in candidates if model_usable(p)), None)


def speech_python():
    if importlib.util.find_spec("faster_whisper"):
        return Path(sys.executable)
    candidates = [HOME / ".cache/lehari-reels/speech-venv/bin/python", HOME / "Library/Application Support/VoiceStudio/runtime/project/.venv/bin/python"]
    for p in candidates:
        if p.is_file():
            check = subprocess.run([str(p), "-B", "-c", "import importlib.util,sys; sys.exit(0 if importlib.util.find_spec('faster_whisper') else 1)"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if check.returncode == 0:
                return p
    return None


def downloader():
    return shutil.which("yt-dlp")


def ytdlp(url, extra, timeout=35):
    tool = downloader()
    if not tool:
        raise ValueError("yt-dlp is not available. Use the authorized browser or a supplied media file.")
    args = [tool, "--ignore-config", "--no-cache-dir", "--no-playlist", "--no-warnings", "--no-progress", "--socket-timeout", "10", "--retries", "0", "--extractor-retries", "0", *extra, url]
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        raise ValueError("Instagram request timed out; use an authorized browser or a supplied file.") from e
    if proc.returncode:
        error = proc.stderr.lower()
        if any(s in error for s in ("login", "log in", "rate-limit", "429", "cookies", "forbidden", "403", "private")):
            raise ValueError("Instagram requires access or rate-limits this request; use authorized playback or provide the file.")
        if any(s in error for s in ("network", "resolve", "connect", "timed out", "ssl", "certificate", "operation not permitted")):
            raise ValueError("Instagram could not be reached from this environment.")
        raise ValueError("Instagram media or metadata is unavailable through this read-only route.")
    return proc.stdout


def probe(url):
    url = canonicalize(url)
    data = json.loads(ytdlp(url, ["--skip-download", "--dump-single-json"]))
    return {"status": "metadata_only", "source": url, "duration_seconds": data.get("duration"), "post_caption": data.get("description"), "subtitle_languages": sorted((data.get("subtitles") or {}).keys()), "automatic_caption_languages": sorted((data.get("automatic_captions") or {}).keys()), "speech_verified": False}


TIME = r"(?:\d+:)?\d{1,2}:\d{2}[,.]\d{1,3}"
CUE = re.compile(rf"^\s*({TIME})\s*-->\s*({TIME})(?:\s+.*)?$")


def seconds(value):
    parts = value.replace(",", ".").split(":")
    result = 0.0
    for part in parts:
        result = result * 60 + float(part)
    return result


def normalize_segments(raw):
    segments = []
    for item in raw:
        if not isinstance(item, dict) or not isinstance(item.get("text"), str):
            raise ValueError("Each timed segment needs start, end and text.")
        try:
            start, end = float(item["start"]), float(item["end"])
        except (KeyError, TypeError, ValueError) as e:
            raise ValueError("Each timed segment needs numeric start and end.") from e
        text = item["text"].strip()
        if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
            raise ValueError("Invalid segment time range.")
        if text:
            segments.append({"start": round(start, 3), "end": round(end, 3), "text": text})
    return sorted(segments, key=lambda x: (x["start"], x["end"]))


def load_captions(path, language):
    path = Path(path).expanduser().resolve(strict=True)
    if path.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("Caption file exceeds the 10 MB limit.")
    contents = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        data = json.loads(contents)
        raw = data.get("segments") if isinstance(data, dict) else data
        if isinstance(data, dict) and not language:
            language = data.get("language")
        if not isinstance(raw, list):
            raise ValueError("JSON must contain a timed segment list.")
    elif path.suffix.lower() in {".srt", ".vtt"}:
        raw = []
        for block in re.split(r"\n\s*\n", contents.replace("\r\n", "\n")):
            lines = block.splitlines()
            for i, line in enumerate(lines):
                cue = CUE.match(line)
                if cue:
                    raw.append({"start": seconds(cue[1]), "end": seconds(cue[2]), "text": "\n".join(lines[i+1:])})
                    break
    else:
        raise ValueError("Use a timed .srt, .vtt or .json file.")
    segments = normalize_segments(raw)
    if not segments:
        raise ValueError("No valid timed caption cues were found.")
    return {"status": "captions_only", "source": path.name, "language": language, "speech_verified": False, "segments": segments}


def captions_link(url, language):
    url = canonicalize(url)
    data = probe(url)
    manual = data["subtitle_languages"]
    auto = data["automatic_caption_languages"]
    available = sorted(set(manual + auto))
    if not available:
        raise ValueError("No platform subtitle tracks are exposed for this link. Try authorized playback or provide media/captions.")
    if not language:
        if len(available) != 1:
            raise ValueError("Choose a subtitle language from: " + ", ".join(available))
        language = available[0]
    if language not in available or not re.fullmatch(r"[A-Za-z0-9_-]{1,35}", language):
        raise ValueError("Requested subtitle language is not available.")
    with tempfile.TemporaryDirectory(prefix="lehari-ig-captions-") as temp:
        root = Path(temp)
        track = "--write-subs" if language in manual else "--write-auto-subs"
        ytdlp(url, ["--skip-download", track, "--sub-langs", "^" + language + "$", "--sub-format", "vtt/srt", "-o", str(root / "captions.%(ext)s")])
        files = [p for p in root.iterdir() if p.suffix.lower() in {".vtt", ".srt"} and p.is_file()]
        if len(files) != 1:
            raise ValueError("A timed SRT/VTT subtitle file could not be obtained.")
        result = load_captions(files[0], language)
    result["source"] = url
    result["caption_kind"] = "platform_manual" if language in manual else "platform_automatic"
    return result


def transcribe(path, language, model):
    path = Path(path).expanduser().resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in MEDIA_SUFFIXES:
        raise ValueError("Select one supported local video or audio file.")
    if not model:
        raise ValueError("No complete local speech model was found; run doctor or supply --model.")
    python = speech_python()
    if not python:
        raise ValueError("No offline faster-whisper runtime was found; use Video Tool or the optional local setup.")
    if not importlib.util.find_spec("faster_whisper"):
        args = [str(python), "-B", str(Path(__file__).resolve()), "transcribe", str(path), "--model", str(model)]
        if language:
            args += ["--language", language]
        env = dict(os.environ, HF_HUB_OFFLINE="1", PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run(args, capture_output=True, text=True, timeout=900, env=env)
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError as e:
            raise ValueError("The local speech runtime did not produce a transcript.") from e
    os.environ["HF_HUB_OFFLINE"] = "1"
    from faster_whisper import WhisperModel
    engine = WhisperModel(str(model), device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True)
    parts, info = engine.transcribe(str(path), language=language, beam_size=3, word_timestamps=False, vad_filter=True, condition_on_previous_text=False)
    segments = normalize_segments([{"start": p.start, "end": p.end, "text": p.text} for p in parts if p.end > p.start])
    if info.duration <= 0:
        raise ValueError("The local file has no decodable audio duration.")
    return {"status": "asr_needs_review" if segments else "no_speech_detected", "source": path.name, "language": info.language, "duration_seconds": info.duration, "speech_verified": False, "segments": segments}


def transcribe_link(url, language, model, authorized):
    if not authorized:
        raise ValueError("Direct media retrieval requires confirmed authorization and no protected music.")
    url = canonicalize(url)
    if not model or not speech_python():
        raise ValueError("Offline speech runtime/model unavailable. No media downloaded.")
    with tempfile.TemporaryDirectory(prefix="lehari-ig-speech-") as temp:
        root = Path(temp)
        ytdlp(url, ["--restrict-filenames", "--max-filesize", "100M", "--no-part", "-f", "bestaudio/best[acodec!=none]", "-o", str(root / "speech.%(ext)s")], timeout=120)
        files = [p for p in root.iterdir() if p.is_file() and p.suffix.lower() in MEDIA_SUFFIXES]
        if len(files) != 1 or files[0].stat().st_size > 100 * 1024 * 1024:
            raise ValueError("No single supported media file was available within the download limit.")
        result = transcribe(files[0], language, model)
    result["source"] = url
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    for name in ("normalize", "probe"):
        sub.add_parser(name).add_argument("url")
    cap = sub.add_parser("captions")
    cap.add_argument("file")
    cap.add_argument("--language")
    link_cap = sub.add_parser("captions-link")
    link_cap.add_argument("url")
    link_cap.add_argument("--language")
    for name in ("transcribe", "transcribe-link"):
        t = sub.add_parser(name)
        t.add_argument("source")
        t.add_argument("--language")
        t.add_argument("--model")
        if name == "transcribe-link":
            t.add_argument("--authorized-speech", action="store_true", help="Confirm authorization to download this media and no protected music.")
    args = parser.parse_args()
    try:
        if args.command == "doctor":
            python, model = speech_python(), find_model()
            result = {"yt_dlp_available": bool(downloader()), "speech_python": str(python) if python else None, "model": str(model) if model else None, "offline_speech_ready": bool(python and model)}
        elif args.command == "normalize":
            result = {"source": canonicalize(args.url)}
        elif args.command == "probe":
            result = probe(args.url)
        elif args.command == "captions":
            result = load_captions(args.file, args.language)
        elif args.command == "captions-link":
            result = captions_link(args.url, args.language)
        elif args.command == "transcribe":
            result = transcribe(args.source, args.language, find_model(args.model))
        else:
            result = transcribe_link(args.source, args.language, find_model(args.model), args.authorized_speech)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        print(json.dumps({"status": "unavailable", "reason": str(e), "speech_verified": False}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result.get("status") == "unavailable")


if __name__ == "__main__":
    raise SystemExit(main())
