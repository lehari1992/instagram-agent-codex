#!/usr/bin/env python3
"""Prepare and inspect Instagram Reels locally with FFmpeg."""

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

STYLES = {
    "studio": ("0x142547", "0xFFFFFF", "&H00472514"),
    "minimal": ("0x171717", "0xFFFFFF", "&H00171717"),
}
CAPTION_FAMILIES = {
    "Anton": "Anton", "ArchivoBlack": "Archivo Black", "InstrumentSerif": "Instrument Serif",
    "Inter": "Inter", "Montserrat": "Montserrat", "PermanentMarker": "Permanent Marker",
    "PlayfairDisplay": "Playfair Display", "SpaceMono": "Space Mono",
}
VERTICAL = "scale=1080:1920:force_original_aspect_ratio=increase:force_divisible_by=2,crop=1080:1920,setsar=1"
LOCAL_INPUT = ["-protocol_whitelist", "file,pipe"]


class StudioError(Exception):
    pass


def run(program, arguments, cwd=None):
    if shutil.which(program) is None:
        raise StudioError(f"Install {program} to use the local Reel studio.")
    completed = subprocess.run(
        [program, "-v", "error", *arguments],
        cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True,
    )
    if completed.returncode:
        raise StudioError(completed.stderr.strip() or f"{program} could not process the video.")
    return completed.stdout


def input_video(path):
    path = path.expanduser().resolve(strict=True)
    if path.suffix.lower() not in (".mp4", ".mov", ".m4v", ".webm", ".mkv") or not path.is_file():
        raise StudioError("Choose a local MP4, MOV, M4V, WebM, or MKV video.")
    data = json.loads(run("ffprobe", [
        *LOCAL_INPUT, "-select_streams", "v:0", "-show_entries", "stream=codec_type:format=duration",
        "-of", "json", str(path),
    ]))
    if not data["streams"]:
        raise StudioError("The file does not contain a video track.")
    seconds = float(data["format"]["duration"])
    if not math.isfinite(seconds) or seconds < 3:
        raise StudioError("Choose a video of at least three seconds with a known duration.")
    return path, seconds


def destination(path, suffix):
    path = path.expanduser().resolve()
    if path.suffix.lower() != suffix:
        raise StudioError(f"Use a {suffix} output path.")
    if path.exists():
        raise StudioError("The output already exists. Choose a different filename.")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def copy_result(temporary_file, output):
    with output.open("xb") as handle, temporary_file.open("rb") as source:
        shutil.copyfileobj(source, handle)
    return str(output)


def edit_brand(path):
    from reel_brand import StudioError as BrandError, load_brand

    try:
        return load_brand(path)
    except BrandError as error:
        # In a direct CLI run, this script and its imported copy have distinct error types.
        raise StudioError(str(error)) from error


def ass_color(hex_color):
    red, green, blue = (hex_color[i:i + 2] for i in (1, 3, 5))
    return f"&H00{blue}{green}{red}"


def edit_fonts(profile, work, *, hook, captions):
    if profile is None:
        return "font=Sans", "", "FontName=Sans"
    from reel_reference_fonts import reference_font_path

    hook_font, caption_dir, caption_style = "font=Sans", "", "FontName=Sans"
    heading = profile.fonts.get("heading") or profile.fonts.get("body")
    if hook and heading:
        path = reference_font_path(heading)
        shutil.copyfile(path, work / "heading-font.ttf")
        hook_font = "fontfile=heading-font.ttf"
    caption = profile.fonts.get("caption") or profile.fonts.get("body")
    if captions and caption:
        path = reference_font_path(caption)
        key = path.stem.split("-", 1)[0].split("[", 1)[0]
        (work / "caption-fonts").mkdir()
        shutil.copyfile(path, work / "caption-fonts" / "caption-font.ttf")
        caption_dir = "fontsdir=caption-fonts:"
        caption_style = f"FontName={CAPTION_FAMILIES[key]}"
        if "Italic" in path.stem:
            caption_style += ",Italic=1"
    return hook_font, caption_dir, caption_style


def render(args):
    source, source_duration = input_video(args.source)
    output = destination(args.output, ".mp4")
    start = args.start
    end = source_duration if args.end is None else args.end
    if not all(math.isfinite(time) for time in (start, end)) or not 0 <= start < end <= source_duration:
        raise StudioError("Choose a start and end within the source video.")
    seconds = end - start
    if seconds < 3:
        raise StudioError("Choose a cut of at least three seconds.")
    if not math.isfinite(args.hook_seconds) or not 0.1 <= args.hook_seconds <= 10:
        raise StudioError("Choose a hook duration from 0.1 to 10 seconds.")
    box, text, subtitle_background = STYLES[args.style]
    brand_path = getattr(args, "brand", None)
    profile = edit_brand(brand_path) if brand_path is not None else None
    caption_colors = ""
    if profile is not None:
        if "bg" in profile.colors:
            box = "0x" + profile.colors["bg"][1:]
            subtitle_background = ass_color(profile.colors["bg"])
            caption_colors += f",BackColour={subtitle_background}"
        if "ink" in profile.colors:
            text = "0x" + profile.colors["ink"][1:]
            caption_colors += f",PrimaryColour={ass_color(profile.colors['ink'])}"
    with tempfile.TemporaryDirectory(prefix="lehari-studio-") as folder:
        work = Path(folder)
        filters = [VERTICAL, "fps=30"]
        hook_font, caption_dir, caption_style = edit_fonts(profile, work, hook=args.hook, captions=args.captions)
        if args.hook:
            clean = " ".join(args.hook.split())
            lines = textwrap.wrap(clean, width=26)
            if not 1 <= len(lines) <= 3:
                raise StudioError("Use a short hook that fits three lines.")
            (work / "hook.txt").write_text("\n".join(lines), encoding="utf-8")
            filters.append(
                f"drawtext=textfile=hook.txt:expansion=none:{hook_font}:"
                f"fontsize=55:fontcolor={text}:box=1:boxcolor={box}@0.96:"
                f"boxborderw=20:x=(w-tw)/2:y=260:enable='lt(t,{min(seconds, args.hook_seconds)})'"
            )
        if args.captions:
            captions = args.captions.expanduser().resolve(strict=True)
            if captions.suffix.lower() != ".srt" or not captions.is_file():
                raise StudioError("Choose a local SRT file timed to the edited clip.")
            (work / "captions.srt").write_text(captions.read_text(encoding="utf-8-sig"), encoding="utf-8")
            filters.append(
                f"subtitles=captions.srt:{caption_dir}force_style='{caption_style},FontSize=14,Alignment=2,"
                f"MarginV=65,BorderStyle=3,Outline=1,Shadow=0,OutlineColour={subtitle_background}{caption_colors}'"
            )
        run("ffmpeg", [
            "-nostdin", *LOCAL_INPUT, "-ss", str(start), "-i", str(source), "-t", str(seconds),
            "-map", "0:v:0", "-map", "0:a:0?", "-sn", "-vf", ",".join(filters),
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart",
            "reel.mp4",
        ], cwd=work)
        return {
            "video": copy_result(work / "reel.mp4", output),
            "duration_seconds": round(seconds, 3), "width": 1080, "height": 1920,
            "style": args.style,
        }


def normalize(args):
    source, seconds = input_video(args.source)
    output = destination(args.output, ".mp4")
    details = json.loads(run("ffprobe", [
        *LOCAL_INPUT, "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
        "-of", "json", str(source),
    ]))
    transfer = details["streams"][0].get("color_transfer")
    hdr = transfer in {"arib-std-b67", "smpte2084"}
    filters = []
    if hdr:
        filters.extend([
            "zscale=t=linear:npl=100", "format=gbrpf32le",
            "tonemap=tonemap=hable:desat=2",
            "zscale=p=bt709:t=bt709:m=bt709:r=limited",
        ])
    filters.extend(["scale='2*trunc(iw/2)':'2*trunc(ih/2)'", "setsar=1", "fps=30", "format=yuv420p"])
    color = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"] if hdr else []
    with tempfile.TemporaryDirectory(prefix="lehari-phone-") as folder:
        work = Path(folder)
        run("ffmpeg", [
            "-nostdin", *LOCAL_INPUT, "-i", str(source), "-filter_threads", "1",
            "-map", "0:v:0", "-map", "0:a:0?", "-sn", "-vf", ",".join(filters),
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-c:a", "aac", "-b:a", "160k", "-map_metadata", "-1", *color,
            "-movflags", "+faststart", "normalized.mp4",
        ], cwd=work)
        return {"video": copy_result(work / "normalized.mp4", output),
                "duration_seconds": seconds, "converted_hdr": hdr}


def sample_times(duration):
    first = [0.2, 1.0, 2.5]
    last = duration - 0.18
    return [*first, *(2.5 + (last - 2.5) * step / 6 for step in range(1, 7))]


def review(args):
    source, seconds = input_video(args.source)
    output = destination(args.output, ".png")
    times = sample_times(seconds)
    with tempfile.TemporaryDirectory(prefix="lehari-review-") as folder:
        work = Path(folder)
        for index, time in enumerate(times):
            label = f"{time:.2f}s"
            run("ffmpeg", [
                "-nostdin", *LOCAL_INPUT, "-ss", label[:-1], "-i", str(source),
                "-frames:v", "1", "-an", "-vf",
                "scale=240:426:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                "pad=240:452:(ow-iw)/2:0:color=0x111111,setsar=1,"
                f"drawtext=text={label}:font=Sans:fontcolor=white:fontsize=15:x=12:y=430",
                f"frame-{index}.png",
            ], cwd=work)
            if not (work / f"frame-{index}.png").exists():
                raise StudioError(f"Could not extract the frame near {label}.")
        run("ffmpeg", [
            "-nostdin", "-framerate", "1", "-i", "frame-%d.png",
            "-vf", "tile=3x3:padding=6:margin=6:color=0x111111", "-frames:v", "1", "review.png",
        ], cwd=work)
        return {
            "contact_sheet": copy_result(work / "review.png", output),
            "sample_seconds": [round(time, 2) for time in times],
            "video_duration_seconds": round(seconds, 3),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    editor = commands.add_parser("render", help="Trim and format owner-provided video")
    editor.add_argument("source", type=Path)
    editor.add_argument("output", type=Path)
    editor.add_argument("--start", type=float, default=0)
    editor.add_argument("--end", type=float)
    editor.add_argument("--captions", type=Path)
    editor.add_argument("--hook")
    editor.add_argument("--hook-seconds", type=float, default=3)
    editor.add_argument("--style", choices=STYLES, default="studio")
    editor.add_argument("--brand", type=Path, help="use brand colors and fonts for the hook and captions")
    frame_check = commands.add_parser("review", help="Create a timecoded contact sheet")
    frame_check.add_argument("source", type=Path)
    frame_check.add_argument("output", type=Path)
    phone = commands.add_parser("normalize", help="Convert a phone clip to edit-ready SDR and constant frame rate")
    phone.add_argument("source", type=Path)
    phone.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        result = {"render": render, "review": review, "normalize": normalize}[args.command](args)
        print(json.dumps(result, indent=2))
    except (StudioError, OSError, ValueError, KeyError) as error:
        print(f"Reel studio: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
