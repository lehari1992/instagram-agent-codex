#!/usr/bin/env python3
"""Render synchronized original and edited video in a portrait comparison."""

import argparse
import json
import math
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps

from reel_brand import load_brand
from reel_reference_fonts import reference_font
from reel_studio import LOCAL_INPUT, StudioError, copy_result, destination, run
from reel_timeline import (
    FPS, VIDEO_EXTENSIONS, Asset, clock, frame_number, input_args, probe, read_plan,
    seconds, sound_filters,
)


COLORS = {"bg": "#132137", "ink": "#F8F3EB", "accent": "#F4AA80", "muted": "#C5D0DD", "secondary": "#7191B7"}


@dataclass(frozen=True)
class Span:
    asset: Asset
    start: float
    frames: int


@dataclass(frozen=True)
class Pane:
    x: int
    y: int
    w: int
    h: int

    @property
    def bounds(self):
        return self.x, self.y, self.x + self.w, self.y + self.h


def video(path):
    path = path.expanduser().resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in VIDEO_EXTENSIONS:
        raise StudioError("Choose a supported local video file.")
    asset = probe(path)
    if asset.video is None:
        raise StudioError(f"{path.name} has no video stream.")
    return asset


def video_frames(asset, start):
    data = json.loads(run("ffprobe", [
        *LOCAL_INPUT, "-select_streams", str(asset.video), "-show_entries", "stream=duration",
        "-of", "json", str(asset.path),
    ]))
    streams = data.get("streams", [])
    stream_length = streams[0].get("duration") if streams else None
    length = asset.length if stream_length in (None, "N/A") else min(asset.length, float(stream_length))
    return max(0, math.floor((length - start) * FPS + 0.0001))


def timeline_spans(timeline, original, start, end):
    if any(cut.asset.path != original.path for cut in timeline.clips):
        raise StudioError("For timeline alignment, each timeline clip must use the supplied original file.")
    cursor = 0
    spans = []
    for cut in timeline.clips:
        next_cursor = cursor + cut.frames
        left, right = max(cursor, start), min(next_cursor, end)
        if right > left:
            spans.append(Span(original, cut.start + (left - cursor) / FPS, right - left))
        cursor = next_cursor
        if cursor >= end:
            break
    return spans


def aligned_spans(args):
    original, edited = video(args.original), video(args.edited)
    original_in = seconds({"original-in": args.original_in}, "original-in", 0)
    edited_in = seconds({"edited-in": args.edited_in}, "edited-in", 0)
    if args.timeline:
        if original_in:
            raise StudioError("The timeline already supplies original in-points. Omit --original-in.")
        timeline = read_plan(args.timeline)
        edited_start = frame_number(edited_in)
        edited_in = edited_start / FPS
        original_available = timeline.frames - edited_start
    else:
        original_available = video_frames(original, original_in)
    edited_available = video_frames(edited, edited_in)
    available = min(original_available, edited_available)
    if args.duration is None:
        if abs(original_available - edited_available) > 1:
            raise StudioError("The clips do not share a clock or length. Supply verified in-points and --duration, or an edit --timeline.")
        frames = available
    else:
        frames = frame_number(seconds({"duration": args.duration}, "duration", None, 1 / FPS))
    if frames < 1 or frames > available:
        raise StudioError("The requested window must fit in both videos.")
    if args.timeline:
        raw = timeline_spans(timeline, original, edited_start, edited_start + frames)
    else:
        raw = [Span(original, original_in, frames)]
    return raw, Span(edited, edited_in, frames)


def even(value):
    return round(value / 2) * 2


def pane_layout(width, height, layout):
    proportions = (.38, .56) if layout == "staggered" else (.46, .46)
    left, right = (even(width * ratio) for ratio in proportions)
    gap = even(width * .025)
    x = even((width - left - right - gap) / 2)
    center = height * .475
    left_h, right_h = even(left * 16 / 9), even(right * 16 / 9)
    return Pane(x, even(center - left_h / 2), left, left_h), Pane(x + left + gap, even(center - right_h / 2), right, right_h)


def face(family, weight, size, caption):
    return reference_font(family, weight, size, text=caption) or ImageFont.load_default(size=size)


def safe_text(value, maximum, label):
    text = " ".join(value.split())
    if len(text) > maximum:
        raise StudioError(f"Keep {label} within {maximum} characters.")
    return text


def fit_label(draw, pane, label, family, width, fill, text_color):
    size = round(width * .029)
    font = face(family, "bold", size, label)
    padding = round(width * .018)
    while font.getlength(label) + 2 * padding > pane.w and size > 9:
        size -= 1
        font = face(family, "bold", size, label)
    if font.getlength(label) + 2 * padding > pane.w:
        raise StudioError("Shorten the comparison label to fit the panel.")
    label_w = round(font.getlength(label)) + 2 * padding
    label_h = round(width * .049)
    start = pane.x + (pane.w - label_w) / 2
    top = pane.y - label_h - round(width * .022)
    draw.rounded_rectangle((start, top, start + label_w, top + label_h), label_h // 2, fill=fill)
    draw.text((start + label_w / 2, top + label_h / 2), label, font=font, anchor="mm", fill=text_color)


def wrapped(text, font, limit):
    lines = []
    for word in text.split():
        candidate = (lines[-1] + " " + word) if lines else word
        if lines and font.getlength(candidate) <= limit:
            lines[-1] = candidate
        else:
            lines.append(word)
    return "\n".join(lines)


def artwork(path, width, height, panes, labels, cta, brand):
    palette = {**COLORS, **(brand.colors if brand is not None else {})}
    fonts = brand.fonts if brand is not None else {}
    bg, ink, accent, muted, secondary = (palette[key] for key in ("bg", "ink", "accent", "muted", "secondary"))
    grade = Image.linear_gradient("L").resize((width, height)).point(lambda value: round(value * .17))
    back = ImageOps.colorize(grade, bg, secondary).convert("RGBA")
    shadow = Image.new("RGBA", back.size)
    pen = ImageDraw.Draw(shadow)
    radius = round(width * .025)
    for pane in panes:
        x, y, right, bottom = pane.bounds
        pen.rounded_rectangle((x - 3, y + radius // 3, right + 3, bottom + radius), radius, fill=(0, 0, 0, 182))
    back.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(width * .019)))
    pen = ImageDraw.Draw(back)
    label_font = fonts.get("body", "Inter")
    for pane, label, fill in zip(panes, labels, (muted, accent)):
        if label:
            red, green, blue = ImageColor.getrgb(fill)
            contrast = "#142038" if .2126 * red + .7152 * green + .0722 * blue >= 151 else "#FFFFFF"
            fit_label(pen, pane, label, label_font, width, fill, contrast)
    if cta:
        max_width = width * .82
        size = round(width * .047)
        family = fonts.get("heading", "Archivo Black")
        font = face(family, "bold", size, cta)
        lines = wrapped(cta, font, max_width)
        while (lines.count("\n") > 1 or any(font.getlength(line) > max_width for line in lines.splitlines())) and size > 12:
            size -= 1
            font = face(family, "bold", size, cta)
            lines = wrapped(cta, font, max_width)
        if lines.count("\n") > 1 or any(font.getlength(line) > max_width for line in lines.splitlines()):
            raise StudioError("Shorten the CTA to fit two lines.")
        top = max(p.y + p.h for p in panes) + round(height * .042)
        pen.multiline_text((width / 2, top), lines, font=font, fill=ink, anchor="mt", align="center", spacing=9)
    alpha = back.getchannel("A")
    cutouts = ImageDraw.Draw(alpha)
    for pane in panes:
        cutouts.rounded_rectangle(pane.bounds, radius, fill=0)
    back.putalpha(alpha)
    back.save(path)


def picture_filter(span, pane):
    return (
        f"setpts=PTS-STARTPTS,fps={FPS},scale=max(2\\,round(iw*sar/2)*2):ih,setsar=1,"
        f"scale={pane.w}:{pane.h}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
        f"pad={pane.w}:{pane.h}:(ow-iw)/2:(oh-ih)/2:color=0x141821,"
        f"format=yuv420p,trim=end_frame={span.frames},setpts=N/({FPS}*TB)"
    )


def compose(raw, edit, plate, width, height, panes, audio):
    inputs = []
    graph = []
    frames = edit.frames
    for index, span in enumerate([*raw, edit]):
        pane = panes[0 if index < len(raw) else 1]
        inputs += input_args(span.asset, span.start)
        graph.append(f"[{index}:{span.asset.video}]{picture_filter(span, pane)}[v{index}]")
    raw_video = "[v0]"
    if len(raw) > 1:
        graph.append(f"{''.join(f'[v{i}]' for i in range(len(raw)))}concat=n={len(raw)}:v=1:a=0[raw]")
        raw_video = "[raw]"
    plate_index = len(raw) + 1
    inputs += ["-i", str(plate)]
    graph.extend([
        f"color=c=0x141821:s={width}x{height}:r={FPS},trim=end_frame={frames}[base]",
        f"[base]{raw_video}overlay={panes[0].x}:{panes[0].y}:shortest=1:repeatlast=0[left]",
        f"[left][v{len(raw)}]overlay={panes[1].x}:{panes[1].y}:shortest=1:repeatlast=0[both]",
        f"[both][{plate_index}:v]overlay=eof_action=repeat:repeatlast=1[video]",
    ])
    choices = list(enumerate(raw)) if audio == "original" else [(len(raw), edit)] if audio == "edited" else []
    sound = []
    if any(span.asset.audio is not None for _, span in choices):
        for index, span in choices:
            track = f"[{index}:{span.asset.audio}]" if span.asset.audio is not None else "anullsrc=r=48000:cl=stereo,"
            graph.append(f"{track}{sound_filters(span.frames, 0)}[a{index}]")
        tracks = [f"[a{index}]" for index, _ in choices]
        track = tracks[0]
        if len(tracks) > 1:
            graph.append(f"{''.join(tracks)}concat=n={len(tracks)}:v=0:a=1[audio]")
            track = "[audio]"
        sound = ["-map", track, "-c:a", "aac", "-b:a", "192k"]
    return inputs, ";".join(graph), sound


def compare(args):
    output = destination(args.output, ".mp4")
    raw, edit = aligned_spans(args)
    width, height = args.width, args.width * 16 // 9
    panes = pane_layout(width, height, args.layout)
    labels = (safe_text(args.original_label, 32, "the original label"), safe_text(args.edited_label, 32, "the edited label"))
    cta = safe_text(args.cta, 120, "the CTA")
    brand = load_brand(args.brand) if args.brand else None
    with tempfile.TemporaryDirectory(prefix="lehari-compare-") as folder:
        work = Path(folder)
        plate = work / "artwork.png"
        artwork(plate, width, height, panes, labels, cta, brand)
        inputs, graph, sound = compose(raw, edit, plate, width, height, panes, args.audio)
        rendered = work / "comparison.mp4"
        run("ffmpeg", [
            "-nostdin", *inputs, "-filter_complex_threads", "2", "-filter_complex", graph,
            "-map", "[video]", *sound, "-frames:v", str(edit.frames), "-t", clock(edit.frames),
            "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-fps_mode", "cfr", "-map_metadata", "-1", "-movflags", "+faststart", str(rendered),
        ])
        frame_count = run("ffprobe", ["-select_streams", "v:0", "-show_entries", "stream=nb_frames",
                                      "-of", "csv=p=0", str(rendered)]).strip()
        if frame_count != str(edit.frames):
            raise StudioError("The decoded comparison ended early. Check the source windows or normalize the inputs to 30 fps.")
        result = copy_result(rendered, output)
    return {"video": result, "width": width, "height": height, "fps": FPS,
            "frames": edit.frames, "duration_seconds": round(edit.frames / FPS, 3),
            "audio": args.audio if sound else "silent", "layout": args.layout,
            "original_spans": [{"start": span.start, "frames": span.frames} for span in raw],
            "edited_in": edit.start}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original", type=Path)
    cli.add_argument("edited", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--cta", default="")
    cli.add_argument("--original-label", default="ORIGINAL")
    cli.add_argument("--edited-label", default="EDITED")
    cli.add_argument("--layout", choices=("staggered", "balanced"), default="staggered")
    cli.add_argument("--width", choices=(360, 540, 720, 1080), type=int, default=1080)
    cli.add_argument("--audio", choices=("edited", "original", "silent"), default="edited")
    cli.add_argument("--original-in", type=float, default=0)
    cli.add_argument("--edited-in", type=float, default=0)
    cli.add_argument("--duration", type=float)
    cli.add_argument("--timeline", type=Path)
    cli.add_argument("--brand", type=Path)
    args = cli.parse_args()
    try:
        print(json.dumps(compare(args), ensure_ascii=False, indent=2))
    except (StudioError, OSError, ValueError, KeyError, OverflowError) as error:
        print(f"LeHari compare: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
