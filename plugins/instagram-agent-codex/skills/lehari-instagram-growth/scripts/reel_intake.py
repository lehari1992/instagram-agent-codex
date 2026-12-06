#!/usr/bin/env python3
"""Inspect a local Reel and prepare timed frames and optional offline speech evidence."""

import argparse
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
import zipfile
from pathlib import Path, PurePosixPath

VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
MODEL_DEFAULT = Path.home() / ".cache" / "lehari-reels" / "faster-whisper-tiny"
FONT_FILTER = "drawtext=font=Sans:fontsize=17:fontcolor=white"
FORBIDDEN_TIMING_KEYS = {"start_ms", "end_ms", "timestamp"}
SRT_INTERVAL = re.compile(
    r"(\d+):([0-5]\d):([0-5]\d)[,.](\d{3})"
    r"\s*-->\s*"
    r"(\d+):([0-5]\d):([0-5]\d)[,.](\d{3})(?:\s+.*)?"
)


class IntakeError(Exception):
    pass


def tool(program, args, *, cwd=None):
    if not shutil.which(program):
        raise IntakeError(f"Install {program} to inspect recordings.")
    process = subprocess.run(
        [program, "-v", "error", *args], cwd=cwd,
        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=180,
    )
    if process.returncode:
        raise IntakeError(process.stderr.strip() or f"{program} could not inspect this recording.")
    return process.stdout


def duration_of(*values):
    for value in values:
        try:
            candidate = float(value)
        except (ValueError, TypeError, OverflowError):
            continue
        if math.isfinite(candidate) and candidate > 0:
            return candidate
    raise IntakeError("No positive video duration was found in the recording.")


def probe(video):
    data = json.loads(tool("ffprobe", [
        "-protocol_whitelist", "file,pipe", "-show_streams", "-show_format", "-of", "json", str(video),
    ]))
    videos = [s for s in data.get("streams", []) if s.get("codec_type") == "video"
              and not s.get("disposition", {}).get("attached_pic")]
    audio = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    if not videos:
        raise IntakeError("This file does not contain a video track.")
    stream = videos[0]
    coded_width, coded_height = int(stream["width"]), int(stream["height"])
    rotations = [side["rotation"] for side in stream.get("side_data_list", []) if "rotation" in side]
    rotation = round(float(rotations[0] if rotations else stream.get("tags", {}).get("rotate", 0)))
    width, height = (coded_height, coded_width) if rotation % 180 == 90 else (coded_width, coded_height)
    return {
        "duration_seconds": duration_of(stream.get("duration"), data.get("format", {}).get("duration")),
        "coded_width": coded_width,
        "coded_height": coded_height,
        "display_width": width,
        "display_height": height,
        "video_codec": stream.get("codec_name"),
        "color_transfer": stream.get("color_transfer"),
        "color_primaries": stream.get("color_primaries"),
        "pixel_format": stream.get("pix_fmt"),
        "rotation_degrees": rotation,
        "nominal_frame_rate": stream.get("avg_frame_rate"),
        "video_stream": stream["index"],
        "audio_stream": audio[0]["index"] if audio else None,
        "audio_codec": audio[0].get("codec_name") if audio else None,
    }


def sample_times(duration):
    """Inspect the opening separately, then sample the rest including the ending."""
    margin = min(0.40, duration * 0.16)
    endpoint = duration - margin
    first = min(0.12, endpoint / 12)
    latest_hook = min(2.65, first + (endpoint - first) / 3)
    early = [first, (first + latest_hook) / 2, latest_hook]
    later = [latest_hook + (endpoint - latest_hook) * fraction / 6 for fraction in range(1, 7)]
    return [round(t, 3) for t in early + later]


def extract_frames(video, metadata, folder):
    frames = []
    for index, second in enumerate(sample_times(metadata["duration_seconds"])):
        file = f"frame-{index}.png"
        # If very sparse video has no decoded frame after a sample, take the previous
        # sample instead; preserve only the real decoded timestamp request.
        display_time = second
        for candidate in (second, max(0, second - 0.5), 0):
            vf = (
                "scale=300:510:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                "pad=300:542:(ow-iw)/2:(510-ih)/2:color=0x141922,setsar=1,"
                f"{FONT_FILTER}:text={candidate:.2f}s:x=14:y=518"
            )
            tool("ffmpeg", [
                "-nostdin", "-protocol_whitelist", "file,pipe", "-ss", str(candidate), "-i", str(video),
                "-map", f"0:{metadata['video_stream']}", "-vf", vf, "-frames:v", "1", "-an", file,
            ], cwd=folder)
            if (folder / file).exists():
                display_time = candidate
                break
        else:
            raise IntakeError(f"Could not decode an image near {second:.2f}s.")
        frames.append({"sample_seconds": display_time, "file": file})
    tool("ffmpeg", [
        "-nostdin", "-protocol_whitelist", "file,pipe", "-framerate", "1", "-i", "frame-%d.png",
        "-vf", "tile=3x3:padding=6:margin=6:color=0x141922", "-frames:v", "1", "contact-sheet.png",
    ], cwd=folder)
    if not (folder / "contact-sheet.png").is_file():
        raise IntakeError("Could not write the visual contact sheet.")
    return frames


def model_path(argument):
    supplied = argument or os.environ.get("LEHARI_WHISPER_MODEL")
    path = Path(supplied).expanduser() if supplied else MODEL_DEFAULT
    initialized = all((path / name).is_file() for name in ("model.bin", "config.json", "tokenizer.json"))
    if initialized:
        return path.resolve()
    if supplied:
        raise IntakeError("The selected local Whisper model directory lacks model.bin, config.json, or tokenizer.json.")
    return None


def has_whisper():
    return importlib.util.find_spec("faster_whisper") is not None


def extract_audio(video, metadata, path):
    tool("ffmpeg", [
        "-nostdin", "-protocol_whitelist", "file,pipe", "-i", str(video),
        "-map", f"0:{metadata['audio_stream']}", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(path),
    ])


def timestamp(values):
    hour, minute, second, millis = (int(item) for item in values)
    return round(hour * 3600 + minute * 60 + second + millis / 1000, 3)


def srt_segments(content):
    for block in re.split(r"\r?\n\s*\r?\n", content.strip()):
        lines = block.splitlines()
        if lines and lines[0].strip().isdigit():
            lines = lines[1:]
        if not lines:
            continue
        match = SRT_INTERVAL.fullmatch(lines[0].strip())
        if not match:
            raise IntakeError("Invalid SRT timestamp. Supply UTF-8 SRT or JSON timecodes in seconds.")
        yield {
            "start": timestamp(match.groups()[:4]), "end": timestamp(match.groups()[4:]),
            "text": " ".join(line.strip() for line in lines[1:]).strip(),
        }


def normalize_segments(raw, duration):
    if not isinstance(raw, list):
        raise IntakeError("Transcript JSON must contain an array of segments.")
    clean = []
    for segment in raw:
        if not isinstance(segment, dict) or FORBIDDEN_TIMING_KEYS & segment.keys():
            raise IntakeError("Transcript segments need start, end, and text, with times in seconds.")
        start, end, value = segment.get("start"), segment.get("end"), segment.get("text")
        valid_times(start, end, duration, "Transcript segment")
        if not isinstance(value, str) or not value.strip():
            raise IntakeError("Transcript segment text must be nonempty.")
        words = segment.get("words", [])
        if not isinstance(words, list):
            raise IntakeError("Transcript words must be an array.")
        cleaned_words = []
        for word in words:
            if not isinstance(word, dict):
                raise IntakeError("A timed word needs start, end, and text.")
            left, right, token = word.get("start"), word.get("end"), word.get("text", word.get("word"))
            valid_times(left, right, duration, "Transcript word")
            if left < start - 0.075 or right > end + 0.075 or not isinstance(token, str) or not token.strip():
                raise IntakeError("Timed words must fit inside their transcript segment.")
            if cleaned_words and left < cleaned_words[-1]["end"] - 0.02:
                raise IntakeError("Timed words must be in order and must not overlap.")
            cleaned_words.append({"start": round(left, 3), "end": round(min(right, duration), 3),
                                  "text": token.strip()})
        entry = {"start": round(start, 3), "end": round(min(end, duration), 3), "text": value.strip()}
        if cleaned_words:
            entry["words"] = cleaned_words
        clean.append(entry)
    return sorted(clean, key=lambda item: (item["start"], item["end"]))


def valid_times(start, end, duration, context):
    if any(type(value) not in (float, int) or not math.isfinite(value) for value in (start, end)):
        raise IntakeError(f"{context} times must be finite numbers in seconds.")
    if not 0 <= start < min(end, duration) or end > duration + 0.15:
        raise IntakeError(f"{context} time is outside the recording.")


def load_transcript(path, duration):
    path = path.expanduser().resolve(strict=True)
    content = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".srt":
        segments = list(srt_segments(content))
        language = None
    elif path.suffix.lower() == ".json":
        data = json.loads(content)
        segments = data.get("segments") if isinstance(data, dict) else data
        language = data.get("language") if isinstance(data, dict) else None
        if language is not None and not isinstance(language, str):
            raise IntakeError("Transcript language must be text.")
    else:
        raise IntakeError("Supply a transcript file ending in .srt or .json.")
    return normalize_segments(segments, duration), language


def transcribe(audio, model_path_, language, duration):
    if not has_whisper():
        raise IntakeError("Offline speech needs faster-whisper installed in the current Python environment.")
    import numpy as np
    from faster_whisper import WhisperModel

    # Decode the sanitized FFmpeg PCM output directly to keep speech independent of
    # installed PyAV container APIs and avoid letting the model open a media path.
    with wave.open(str(audio), "rb") as pcm:
        samples = np.frombuffer(pcm.readframes(pcm.getnframes()), dtype="<i2").astype(np.float32) / 32768
    model = WhisperModel(str(model_path_), device="cpu", compute_type="int8", cpu_threads=2,
                         local_files_only=True)
    segments, info = model.transcribe(
        samples, language=language, beam_size=3, word_timestamps=True, vad_filter=True,
        condition_on_previous_text=False,
    )
    raw = []
    for segment in segments:
        start, end = max(0, float(segment.start)), min(float(segment.end), duration)
        if end <= start or not segment.text.strip():
            continue
        words = []
        previous = start
        for word in (segment.words or []):
            left, right = max(previous, float(word.start)), min(end, float(word.end))
            if right - left >= 0.025 and word.word.strip():
                words.append({"start": left, "end": right, "text": word.word.strip()})
                previous = right
        raw.append({"start": start, "end": end, "text": segment.text, "words": words})
    return normalize_segments(raw, duration), info.language


def dump(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def extract_uploaded_clip(path, stage):
    if path.suffix.lower() != ".zip":
        return path, path.name
    with zipfile.ZipFile(path) as archive:
        candidates = []
        for member in archive.infolist():
            original = PurePosixPath(member.filename.replace("\\", "/"))
            if (not member.is_dir() and original.suffix.lower() in VIDEO_EXTENSIONS
                    and not any(part.startswith(".") or part == "__MACOSX" for part in original.parts)):
                candidates.append((member, original.name, original.suffix.lower()))
        if len(candidates) != 1:
            raise IntakeError("Attach a ZIP containing one video. Attach additional takes as separate files.")
        member, original_name, extension = candidates[0]
        # Give the extracted clip a fixed local name so the ZIP cannot control write paths.
        clip = stage / ("source-video" + extension)
        if member.file_size > shutil.disk_usage(stage).free:
            raise IntakeError("There is insufficient workspace space to unpack the recording.")
        with archive.open(member) as source, clip.open("xb") as target:
            shutil.copyfileobj(source, target)
    return clip, original_name


def inspect(args):
    attachment = args.video.expanduser().resolve(strict=True)
    if not attachment.is_file() or attachment.suffix.lower() not in VIDEO_EXTENSIONS | {".zip"}:
        raise IntakeError("Choose a local MOV, MP4, M4V, WebM, MKV, or single-video ZIP file.")
    out = args.output.expanduser().resolve()
    if out.exists():
        raise IntakeError("The intake output directory already exists. Choose a new path.")
    if args.language and not re.fullmatch(r"[a-z]{2,3}", args.language):
        raise IntakeError("Provide a two- or three-letter speech language code.")
    model = model_path(args.whisper_model) if not args.transcript else None
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".lehari-intake-", dir=out.parent) as temp:
        stage = Path(temp) / "intake"
        stage.mkdir()
        video, filename = extract_uploaded_clip(attachment, stage)
        extracted = video != attachment
        info = probe(video)
        files = extract_frames(video, info, stage)
        speech = {"state": "unavailable", "source": None}
        language = None
        segments = []
        if args.transcript:
            segments, language = load_transcript(args.transcript, info["duration_seconds"])
            speech = {"state": "available" if segments else "empty", "source": "provided"}
        if info["audio_stream"] is None and not args.transcript:
            speech["state"] = "no-audio"
        speech_ready = model and has_whisper()
        if info["audio_stream"] is not None and not args.transcript and not speech_ready:
            speech["reason"] = "local-model-missing" if not model else "python-package-missing"
        if info["audio_stream"] is not None and (args.export_audio or speech_ready):
            audio = stage / ("speech.wav" if args.export_audio else ".analysis.wav")
            extract_audio(video, info, audio)
            if speech_ready:
                try:
                    segments, language = transcribe(audio, model, args.language, info["duration_seconds"])
                except (IntakeError, ImportError, OSError, RuntimeError, TypeError, ValueError, wave.Error):
                    speech["reason"] = "local-transcription-failed"
                else:
                    speech = {"state": "available" if segments else "no-speech-detected", "source": "offline-whisper"}
            if not args.export_audio:
                audio.unlink()
            else:
                speech["audio_preview"] = "speech.wav"
        if speech["source"]:
            speech["transcript"] = "transcript.json"
            dump(stage / "transcript.json", {"language": language or args.language, "segments": segments})
        report = {
            "source_filename": filename, "extracted_video": video.name if extracted else None,
            "video": info, "contact_sheet": "contact-sheet.png", "sampled_frames": files, "speech": speech,
        }
        dump(stage / "intake.json", report)
        if out.exists():
            raise IntakeError("The intake output directory already exists.")
        stage.rename(out)
    return {"output": str(out), **report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    doctor = commands.add_parser("doctor", help="Check local media tools and transcription availability")
    doctor.add_argument("--whisper-model", type=Path)
    scan = commands.add_parser("inspect", help="Extract a contact sheet and available speech evidence")
    scan.add_argument("video", type=Path)
    scan.add_argument("output", type=Path)
    transcript = scan.add_mutually_exclusive_group()
    transcript.add_argument("--whisper-model", type=Path)
    transcript.add_argument("--transcript", type=Path, help="Use UTF-8 SRT or segment JSON you already have")
    scan.add_argument("--language", help="Hint for offline speech, such as en, sr, or zh")
    scan.add_argument("--export-audio", action="store_true", help="Keep a separate audio preview for review")
    args = parser.parse_args()
    try:
        if args.command == "doctor":
            model = model_path(args.whisper_model)
            result = {"ffmpeg": bool(shutil.which("ffmpeg")), "ffprobe": bool(shutil.which("ffprobe")),
                      "faster_whisper": has_whisper(), "local_model": str(model) if model else None,
                      "offline_transcription": bool(model and has_whisper())}
        else:
            result = inspect(args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (IntakeError, OSError, subprocess.TimeoutExpired, RuntimeError, ImportError,
            ValueError, KeyError, zipfile.BadZipFile) as error:
        print(f"Reel intake: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
