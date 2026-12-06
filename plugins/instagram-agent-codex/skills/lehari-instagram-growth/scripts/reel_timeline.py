#!/usr/bin/env python3
"""Assemble vertical Reels from local clips, overlays, and audio tracks."""

import argparse
import json
import math
import sys
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from reel_studio import LOCAL_INPUT, StudioError, copy_result, destination, run

FPS = 30
AUDIO_RATE = 48_000
SAMPLES_PER_FRAME = AUDIO_RATE // FPS
WIDTH, HEIGHT = 1080, 1920
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
AUDIO_EXTENSIONS = VIDEO_EXTENSIONS | {".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg"}
SAFE_FORMATS = (
    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,mp3,wav,aac,flac,ogg,"
    "image2,png_pipe,jpeg_pipe,webp_pipe"
)
PLACEMENTS = {"full": (0, 0), "upper-left": (42, 180), "upper-right": (678, 180)}
SOUND_FORMAT = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"


@dataclass(frozen=True)
class Asset:
    path: Path
    video: int | None
    audio: int | None
    length: float | None
    image: bool = False


@dataclass(frozen=True)
class Cut:
    asset: Asset
    start: float
    frames: int
    fit: str
    gain: float = 0
    mute: bool = False


@dataclass(frozen=True)
class Overlay:
    cut: Cut
    at: int
    placement: str


@dataclass(frozen=True)
class Track:
    asset: Asset
    at: int
    start: float
    frames: int
    gain: float
    loop: bool
    duck: bool


@dataclass(frozen=True)
class Timeline:
    clips: list[Cut]
    overlays: list[Overlay]
    voiceover: Track | None
    music: Track | None

    @property
    def frames(self):
        return sum(clip.frames for clip in self.clips)


def settings(value, allowed, label):
    if not isinstance(value, dict):
        raise StudioError(f"{label} must be a JSON object.")
    if extra := sorted(set(value) - allowed):
        raise StudioError(f"{label} has unknown fields: {', '.join(extra)}.")
    return value


def seconds(data, name, default, minimum=0, maximum=None):
    value = data.get(name, default)
    if type(value) not in (int, float) or not math.isfinite(value):
        raise StudioError(f"{name} must be a finite number.")
    if value < minimum or (maximum is not None and value > maximum):
        interval = f"{minimum} to {maximum}" if maximum is not None else f"at least {minimum}"
        raise StudioError(f"{name} must be {interval}.")
    return value


def flag(data, name, default=False):
    value = data.get(name, default)
    if type(value) is not bool:
        raise StudioError(f"{name} must be true or false.")
    return value


def option(data, name, default, choices):
    value = data.get(name, default)
    if not isinstance(value, str) or value not in choices:
        raise StudioError(f"{name} must be one of {', '.join(sorted(choices))}.")
    return value


def frame_number(value):
    return round(value * FPS)


def clock(frames):
    return f"{frames / FPS:.6f}"


def local_file(folder, data, extensions):
    value = data.get("file")
    if not isinstance(value, str) or not value:
        raise StudioError("Each media entry needs a local file path.")
    path = (folder / Path(value).expanduser()).resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in extensions:
        raise StudioError(f"Unsupported local media file: {path.name}.")
    return path


@lru_cache(maxsize=128)
def probe(path):
    image = path.suffix.lower() in IMAGE_EXTENSIONS
    payload = json.loads(run("ffprobe", [
        *LOCAL_INPUT, "-format_whitelist", SAFE_FORMATS,
        "-show_entries", "format=duration:stream=index,codec_type:stream_disposition=attached_pic",
        "-of", "json", str(path),
    ]))
    video = next((
        stream["index"] for stream in payload.get("streams", [])
        if stream["codec_type"] == "video" and not stream.get("disposition", {}).get("attached_pic")
    ), None)
    audio = next((
        stream["index"] for stream in payload.get("streams", []) if stream["codec_type"] == "audio"
    ), None)
    raw_duration = payload.get("format", {}).get("duration")
    length = float(raw_duration) if raw_duration not in (None, "N/A") else None
    if not image and (length is None or not math.isfinite(length) or length <= 0):
        raise StudioError(f"{path.name} needs a known positive duration.")
    return Asset(path, video, audio, length, image)


def read_cut(folder, data, is_overlay=False):
    allowed = {"file", "start", "duration", "fit"}
    allowed |= {"at", "placement"} if is_overlay else {"gain_db", "mute"}
    settings(data, allowed, "Overlay" if is_overlay else "Clip")
    extensions = VIDEO_EXTENSIONS | IMAGE_EXTENSIONS if is_overlay else VIDEO_EXTENSIONS
    asset = probe(local_file(folder, data, extensions))
    if asset.video is None:
        raise StudioError(f"{asset.path.name} needs a video track.")
    start = seconds(data, "start", 0)
    if asset.image and start != 0:
        raise StudioError("An image overlay starts at 0 within its source file.")
    available = None if asset.image else asset.length - start
    length = seconds(data, "duration", available, 1 / FPS)
    frames = frame_number(length)
    if available is not None and (available <= 0 or frames / FPS > available + 0.5 / FPS):
        raise StudioError(f"The requested cut extends beyond {asset.path.name}.")
    return Cut(asset, start, frames, option(data, "fit", "cover", {"cover", "contain"}),
               seconds(data, "gain_db", 0, -60, 12), flag(data, "mute"))


def read_track(folder, data, total, music=False):
    allowed = {"file", "start", "at", "duration", "gain_db"}
    if music:
        allowed |= {"loop", "duck"}
    settings(data, allowed, "Music" if music else "Voiceover")
    asset = probe(local_file(folder, data, AUDIO_EXTENSIONS))
    if asset.audio is None:
        raise StudioError(f"{asset.path.name} needs an audio track.")
    start = seconds(data, "start", 0)
    remaining = asset.length - start
    if remaining <= 0:
        raise StudioError(f"The audio start is beyond {asset.path.name}.")
    at = frame_number(seconds(data, "at", 0))
    room = (total - at) / FPS
    loop = flag(data, "loop")
    length = seconds(data, "duration", room if loop else min(room, remaining), 1 / FPS)
    frames = frame_number(length)
    if at + frames > total:
        raise StudioError("The audio track extends beyond the timeline.")
    if not loop and frames / FPS > remaining + 0.5 / FPS:
        raise StudioError(f"The audio cut extends beyond {asset.path.name}.")
    return Track(asset, at, start, frames, seconds(data, "gain_db", -18 if music else 0, -60, 12),
                 loop, flag(data, "duck"))


def read_plan(manifest):
    manifest = manifest.expanduser().resolve(strict=True)
    data = settings(json.loads(manifest.read_text(encoding="utf-8")),
                    {"clips", "overlays", "voiceover", "music"}, "Timeline")
    if not isinstance(data.get("clips"), list) or not data["clips"]:
        raise StudioError("Supply at least one clip.")
    if not isinstance(data.get("overlays", []), list):
        raise StudioError("overlays must be a list.")
    folder = manifest.parent
    clips = [read_cut(folder, clip) for clip in data["clips"]]
    frames = sum(clip.frames for clip in clips)
    if frames < 3 * FPS:
        raise StudioError("A Reel timeline must be at least three seconds long.")
    overlays = []
    for entry in data.get("overlays", []):
        cut = read_cut(folder, entry, is_overlay=True)
        at = frame_number(seconds(entry, "at", 0))
        if at + cut.frames > frames:
            raise StudioError("An overlay extends beyond the timeline.")
        overlays.append(Overlay(cut, at, option(entry, "placement", "full", PLACEMENTS)))
    voice = read_track(folder, data["voiceover"], frames) if "voiceover" in data else None
    music = read_track(folder, data["music"], frames, music=True) if "music" in data else None
    return Timeline(clips, overlays, voice, music)


def summarize(timeline):
    return {
        "duration_seconds": round(timeline.frames / FPS, 3),
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "clips": [{"file": clip.asset.path.name, "duration_seconds": round(clip.frames / FPS, 3)}
                  for clip in timeline.clips],
        "overlays": [{"file": overlay.cut.asset.path.name, "at": round(overlay.at / FPS, 3),
                      "placement": overlay.placement} for overlay in timeline.overlays],
        "voiceover": timeline.voiceover is not None,
        "music": timeline.music is not None,
        "music_ducking": timeline.music.duck if timeline.music else False,
    }


def input_args(asset, start, loop=False):
    seek = ["-ss", f"{start:.6f}"] if start else []
    looping = ["-stream_loop", "-1"] if loop else []
    return seek + looping + [
        *LOCAL_INPUT, "-format_whitelist", SAFE_FORMATS, "-threads", "2", "-i", str(asset.path),
    ]


def video_filters(cut, width, height):
    if cut.fit == "cover":
        geometry = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase:force_divisible_by=2,"
            f"crop={width}:{height}"
        )
    else:
        geometry = (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2"
        )
    return (
        f"setpts=PTS-STARTPTS,fps={FPS},{geometry},setsar=1,format=yuv420p,"
        f"tpad=stop_mode=clone:stop_duration={clock(cut.frames)},trim=end_frame={cut.frames},"
        f"setpts=N/({FPS}*TB)"
    )


def sound_filters(frames, gain):
    samples = frames * SAMPLES_PER_FRAME
    return (
        f"aresample={AUDIO_RATE}:first_pts=0,{SOUND_FORMAT},volume={gain:g}dB,"
        f"apad=whole_len={samples},atrim=end_sample={samples},asetpts=N/SR/TB"
    )


def create_filter_graph(timeline):
    args = []
    graphs = []
    pairs = []
    for index, cut in enumerate(timeline.clips):
        args += input_args(cut.asset, cut.start)
        graphs.append(f"[{index}:{cut.asset.video}]{video_filters(cut, WIDTH, HEIGHT)}[v{index}]")
        if cut.asset.audio is None or cut.mute:
            signal = "anullsrc=r=48000:cl=stereo,"
        else:
            signal = f"[{index}:{cut.asset.audio}]"
        graphs.append(f"{signal}{sound_filters(cut.frames, cut.gain)}[a{index}]")
        pairs.append(f"[v{index}][a{index}]")
    graphs.append(f"{''.join(pairs)}concat=n={len(pairs)}:v=1:a=1[joined][abase]")
    graphs.append(f"[joined]setpts=N/({FPS}*TB)[vbase]")
    video = "[vbase]"
    index = len(pairs)
    for overlay in timeline.overlays:
        cut, at = overlay.cut, overlay.at
        args += input_args(cut.asset, cut.start)
        width, height = (WIDTH, HEIGHT) if overlay.placement == "full" else (360, 640)
        x, y = PLACEMENTS[overlay.placement]
        graphs.append(f"[{index}:{cut.asset.video}]{video_filters(cut, width, height)},"
                      f"setpts=PTS+{at}/({FPS}*TB)[overlay{index}]")
        graphs.append(f"{video}[overlay{index}]overlay=x={x}:y={y}:"
                      f"eof_action=pass:repeatlast=0:enable='gte(t*{FPS},{at}-0.001)"
                      f"*lt(t*{FPS},{at + cut.frames}-0.001)'[layer{index}]")
        video = f"[layer{index}]"
        index += 1

    for track, label in ((timeline.voiceover, "voice"), (timeline.music, "music")):
        if track is None:
            continue
        args += input_args(track.asset, track.start, track.loop)
        samples = track.at * SAMPLES_PER_FRAME
        graphs.append(f"[{index}:{track.asset.audio}]{sound_filters(track.frames, track.gain)},"
                      f"adelay={samples}S:all=1,apad=whole_len={timeline.frames * SAMPLES_PER_FRAME}"
                      f"[{label}]")
        index += 1

    audio = "[abase]"
    if timeline.voiceover:
        graphs.append("[abase][voice]amix=inputs=2:duration=first:normalize=0[spoken]")
        audio = "[spoken]"
    if timeline.music:
        music = "[music]"
        if timeline.music.duck:
            graphs.append(f"{audio}asplit=2[main][sidechain]")
            graphs.append("[music][sidechain]sidechaincompress=threshold=0.025:ratio=8:"
                          "attack=40:release=350[ducked]")
            audio, music = "[main]", "[ducked]"
        graphs.append(f"{audio}{music}amix=inputs=2:duration=first:normalize=0[mixed]")
        audio = "[mixed]"
    graphs.append(f"{audio}alimiter=limit=0.95:level=false:latency=true[finalaudio]")
    return args, ";".join(graphs), video


def render(timeline, output):
    output = destination(output, ".mp4")
    inputs, graph, video = create_filter_graph(timeline)
    with tempfile.TemporaryDirectory(prefix="lehari-timeline-") as work:
        rendered = Path(work) / "reel.mp4"
        run("ffmpeg", [
            "-nostdin", *inputs, "-filter_complex_threads", "2", "-filter_complex", graph,
            "-map", video, "-map", "[finalaudio]", "-t", clock(timeline.frames),
            "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-r", str(FPS), "-fps_mode", "cfr",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            str(rendered),
        ])
        return {"video": copy_result(rendered, output), **summarize(timeline)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="Check media, timings, and track layout")
    plan.add_argument("manifest", type=Path)
    editor = commands.add_parser("render", help="Render a validated timeline locally")
    editor.add_argument("manifest", type=Path)
    editor.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        timeline = read_plan(args.manifest)
        result = render(timeline, args.output) if args.command == "render" else summarize(timeline)
        print(json.dumps(result, indent=2))
    except (StudioError, OSError, ValueError, KeyError, OverflowError) as error:
        print(f"Reel timeline: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
