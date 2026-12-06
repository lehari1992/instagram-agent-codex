#!/usr/bin/env python3
"""Render original, timed LeHari graphics and grades on local vertical video."""

import argparse
import json
import math
import sys
import tempfile
import textwrap
from dataclasses import dataclass
from pathlib import Path

from reel_studio import LOCAL_INPUT, VERTICAL, StudioError, copy_result, destination, input_video, run

FRAME = (1080, 1920)
PANELS = {
    "full": (0, 0, 1080, 1920),
    "top": (0, 0, 1080, 960),
    "bottom": (0, 960, 1080, 960),
    "left": (0, 0, 540, 1920),
    "right": (540, 0, 540, 1920),
}
PRESETS = {
    "lehari": {"background": "101C31", "text": "F7F6F1", "accent": "FF9A52", "muted": "B7C7DD"},
    "paper": {"background": "F7F3E8", "text": "132633", "accent": "9B391A", "muted": "41556A"},
    "after-dark": {"background": "17112B", "text": "FAF7FF", "accent": "CBB5FF", "muted": "CCBDDB"},
}
GRADES = {
    "warm": "contrast=1.10:brightness=0.015:saturation=1.18",
    "cool": "contrast=1.10:brightness=-0.015:saturation=0.82:gamma_b=1.13:gamma_r=0.92",
    "mono": "contrast=1.17:saturation=0",
}
FIELDS = {
    "headline": {"text"},
    "lower-third": {"text", "detail"},
    "proof-card": {"text", "detail"},
    "metric-card": {"value", "text"},
    "checklist": {"text", "items"},
    "word-captions": {"words"},
    "progress": set(),
    "glow-title": {"text"},
    "floating-notes": {"labels"},
    "edit-board": {"text", "labels"},
    "grade": {"look"},
}
COMMON = {"effect", "start", "end", "panel", "region"}


@dataclass(frozen=True)
class Region:
    x: int
    y: int
    w: int
    h: int

    def xy(self, x, y):
        return self.x + round(x * self.w / FRAME[0]), self.y + round(y * self.h / FRAME[1])

    @property
    def clip(self):
        return f"{self.x},{self.y},{self.x + self.w},{self.y + self.h}"

    @property
    def type_scale(self):
        return math.sqrt(self.w * self.h / (FRAME[0] * FRAME[1]))


def number(value, name):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise StudioError(f"{name} must be a finite number.")
    return value


def plain(value, limit, name):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise StudioError(f"{name} must be readable text of 1 to {limit} characters.")
    if any(ord(char) < 32 and char != "\n" for char in value):
        raise StudioError(f"{name} contains an unsupported control character.")
    return value.strip().translate(str.maketrans({"\\": "＼", "{": "｛", "}": "｝"}))


def coordinates(cue, default_panel):
    if "region" not in cue:
        panel = cue.get("panel", default_panel)
        if panel not in PANELS:
            raise StudioError("Choose panel full, top, bottom, left, or right.")
        return Region(*PANELS[panel])
    if "panel" in cue:
        raise StudioError("Set panel or region per layer.")
    rect = cue["region"]
    if not isinstance(rect, list) or len(rect) != 4:
        raise StudioError("region is [x, y, width, height] in normalized frame coordinates.")
    x, y, w, h = (number(item, "region coordinate") for item in rect)
    if min(x, y) < 0 or min(w, h) < 0.15 or x + w > 1.00000001 or y + h > 1.00000001:
        raise StudioError("Custom regions must fit in frame and be at least 15% of its width and height.")
    left, top = (round(x * FRAME[0] / 2) * 2, round(y * FRAME[1] / 2) * 2)
    right, bottom = (round((x + w) * FRAME[0] / 2) * 2, round((y + h) * FRAME[1] / 2) * 2)
    return Region(left, top, right - left, bottom - top)


def parse(project, duration):
    data = json.loads(project.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or set(data) - {"preset", "panel", "layers"}:
        raise StudioError("Use preset, optional default panel, and layers.")
    preset = data.get("preset", "lehari")
    default_panel = data.get("panel", "full")
    if preset not in PRESETS or default_panel not in PANELS:
        raise StudioError("Choose a supported preset and panel.")
    layers = data.get("layers")
    if not isinstance(layers, list) or not 1 <= len(layers) <= 120:
        raise StudioError("An effects project needs between 1 and 120 layers.")
    for index, cue in enumerate(layers, 1):
        if not isinstance(cue, dict) or not isinstance(cue.get("effect"), str):
            raise StudioError(f"Layer {index} needs an effect.")
        effect = cue["effect"]
        if effect not in FIELDS or FIELDS[effect] - cue.keys() or cue.keys() - COMMON - FIELDS[effect]:
            raise StudioError(f"Layer {index} has an unknown effect or incorrect fields.")
        start, end = (number(cue.get(key), f"layer {index} {key}") for key in ("start", "end"))
        if not 0 <= start <= end - 0.079999 or end > duration + 0.045:
            raise StudioError(f"Layer {index} must span at least 0.08 seconds within the source cut.")
        cue["end"] = min(end, duration)
        cue["region"] = coordinates(cue, default_panel)
        for name, limit in (("text", 115), ("detail", 125), ("value", 14)):
            if name in cue:
                cue[name] = plain(cue[name], limit, f"layer {index} {name}")
        if effect == "grade" and cue["look"] not in GRADES:
            raise StudioError(f"Layer {index} needs an available grade.")
        if effect == "checklist":
            validate_items(cue)
        if effect == "word-captions":
            validate_words(cue)
        if "labels" in cue:
            labels = cue["labels"]
            if not isinstance(labels, list) or not 1 <= len(labels) <= 4:
                raise StudioError("Supply 1 to 4 labels.")
            cue["labels"] = [plain(label, 22, "label").replace("\n", " ") for label in labels]
    return preset, layers


def validate_items(cue):
    items = cue["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 4:
        raise StudioError("A checklist needs 1 to 4 items.")
    previous = cue["start"]
    for item in items:
        if not isinstance(item, dict) or item.keys() != {"at", "text"}:
            raise StudioError("Each checklist item needs at and text.")
        at = number(item["at"], "checklist item at")
        if not previous <= at <= cue["end"] - 0.08:
            raise StudioError("Checklist items need ascending reveal times inside the layer.")
        previous = at
        item["text"] = plain(item["text"], 42, "checklist text").replace("\n", " ")


def validate_words(cue):
    words = cue["words"]
    if not isinstance(words, list) or not 1 <= len(words) <= 300:
        raise StudioError("Word captions need 1 to 300 timed words.")
    previous = cue["start"]
    for word in words:
        if not isinstance(word, dict) or word.keys() != {"start", "end", "text"}:
            raise StudioError("Each caption word needs start, end, and text.")
        start, end = (number(word[key], f"word {key}") for key in ("start", "end"))
        if not previous <= start <= end - 0.025 or end > cue["end"] + 0.0001:
            raise StudioError("Word intervals must be sequential, non-overlapping, and inside the layer.")
        previous = end
        word["text"] = plain(word["text"], 28, "caption word").replace("\n", " ")


def ass_color(rgb):
    return rgb[4:6] + rgb[2:4] + rgb[:2]


def stamp(seconds):
    cs = round(seconds * 100)
    whole, fraction = divmod(cs, 100)
    minutes, second = divmod(whole, 60)
    hour, minute = divmod(minutes, 60)
    return f"{hour}:{minute:02}:{second:02}.{fraction:02}"


def wrap(text, width, maximum_lines):
    lines = []
    for line in text.splitlines():
        lines.extend(textwrap.wrap(line, width=width, break_long_words=True, break_on_hyphens=False))
    if len(lines) > maximum_lines:
        raise StudioError("Text is too long for this layout. Shorten the wording or use a larger region.")
    return r"\N".join(lines)


class Artwork:
    def __init__(self, palette):
        self.palette = palette
        self.events = []
        self.region = Region(*PANELS["full"])

    def add(self, lane, start, end, tags, display):
        if stamp(end) != stamp(start):
            self.events.append(
                f"Dialogue: {lane},{stamp(start)},{stamp(end)},Default,,0,0,0,,"
                + "{" + f"\\clip({self.region.clip}){tags}" + "}" + display
            )

    def rectangle(self, lane, start, end, rect, ink, alpha="00", fade=True):
        x1, y1 = self.region.xy(*rect[:2])
        x2, y2 = self.region.xy(*rect[2:])
        motion = r"\fad(125,90)" if fade else ""
        tags = (r"\an7\pos(0,0)\p1\bord0\shad0" + f"\\c&H{ass_color(ink)}&\\alpha&H{alpha}&" + motion)
        self.add(lane, start, end, tags, f"m {x1} {y1} l {x2} {y1} {x2} {y2} {x1} {y2}")

    def text(self, lane, start, end, x, y, text, size, ink, *, align=7, fade=True, motion=False, style=""):
        size = max(14, round(size * self.region.type_scale))
        px, py = self.region.xy(x, y)
        move = f"\\move({px},{py + 14},{px},{py},0,150)" if motion else f"\\pos({px},{py})"
        fades = r"\fad(130,100)" if fade else ""
        tags = f"\\an{align}{move}\\fs{size}\\c&H{ass_color(ink)}&\\bord0\\shad0{fades}{style}"
        self.add(lane, start, end, tags, text)

    def text_width(self, characters):
        return max(7, round(characters * self.region.w / FRAME[0] / self.region.type_scale))


def card(art, lane, cue):
    start, end = cue["start"], cue["end"]
    palette = art.palette
    bg, fg, accent, muted = (palette[key] for key in ("background", "text", "accent", "muted"))
    effect = cue["effect"]
    if effect == "headline":
        words = wrap(cue["text"], art.text_width(23), 3)
        art.rectangle(lane, start, end, (76, 196, 976, 502), bg, "14")
        art.rectangle(lane, start, end, (76, 196, 976, 205), accent)
        art.text(lane + 1, start, end, 526, 350, words, 70, fg, align=5, motion=True)
        return
    if effect == "metric-card":
        art.rectangle(lane, start, end, (92, 608, 926, 1118), bg, "05")
        art.rectangle(lane, start, end, (92, 608, 106, 1118), accent)
        art.text(lane + 1, start, end, 146, 665, wrap(cue["value"], art.text_width(9), 2), 112, accent,
                 motion=True)
        art.text(lane + 2, start, end, 150, 928, wrap(cue["text"], art.text_width(27), 2), 46, fg)
        return
    y = 1230 if effect == "lower-third" else 715
    art.rectangle(lane, start, end, (80, y, 954, y + 332), bg, "12")
    art.rectangle(lane, start, end, (80, y, 92, y + 332), accent)
    art.text(lane + 1, start, end, 126, y + 27, wrap(cue["text"], art.text_width(26), 2), 58, fg, motion=True)
    art.text(lane + 2, start, end, 128, y + 174, wrap(cue["detail"], art.text_width(41), 3), 37, muted)


def checklist(art, lane, cue):
    start, end = cue["start"], cue["end"]
    items = cue["items"]
    palette = art.palette
    art.rectangle(lane, start, end, (76, 393, 940, 665 + 162 * len(items)), palette["background"], "05")
    art.rectangle(lane + 1, start, end, (76, 393, 940, 403), palette["accent"])
    art.text(lane + 1, start, end, 127, 448, wrap(cue["text"], art.text_width(27), 2), 57, palette["text"])
    for index, item in enumerate(items):
        y = 643 + 162 * index
        text = wrap(item["text"], art.text_width(32), 2)
        art.text(lane + 2, start, item["at"], 194, y + 12, text, 42, palette["muted"], fade=False)
        art.rectangle(lane + 2, item["at"], end, (120, y + 9, 172, y + 61), palette["accent"])
        art.text(lane + 3, item["at"], end, 146, y + 34, "✓", 40, palette["background"], align=5, motion=True)
        art.text(lane + 3, item["at"], end, 194, y + 12, text, 42, palette["text"], motion=True)


def phrases(words, letter_limit):
    group = []
    for word in words:
        if group and (len(group) >= 4 or word["start"] - group[-1]["end"] > 0.55
                      or len(" ".join(entry["text"] for entry in [*group, word])) > letter_limit):
            yield group
            group = []
        group.append(word)
    if group:
        yield group


def word_captions(art, lane, cue):
    palette = art.palette
    foreground = ass_color(palette["text"])
    accent = ass_color(palette["accent"])
    for group in phrases(cue["words"], art.text_width(31)):
        begin, end = group[0]["start"], group[-1]["end"]
        art.rectangle(lane, begin, end, (100, 1344, 946, 1530), palette["background"], "1A", fade=False)
        for index, word in enumerate(group):
            until = group[index + 1]["start"] if index + 1 < len(group) else word["end"]
            words = [entry["text"] for entry in group]
            words[index] = r"{\c&H" + accent + "&}" + words[index] + r"{\c&H" + foreground + "&}"
            # Preserve brightness of the active syllable; shrink long phrases into the safe area.
            size = min(59, int(61 * art.text_width(28) / len(" ".join(entry["text"] for entry in group))))
            art.text(lane + 1, word["start"], until, 523, 1435, " ".join(words), size, palette["text"],
                     align=5, fade=False)


def progress(art, lane, cue):
    start, end = cue["start"], cue["end"]
    art.rectangle(lane, start, end, (80, 148, 968, 164), art.palette["background"], "00", fade=False)
    steps = min(90, max(2, math.ceil((end - start) * 15)))
    for index in range(steps):
        left = start + (end - start) * index / steps
        right = start + (end - start) * (index + 1) / steps
        art.rectangle(lane + 1, left, right, (80, 148, 80 + round(888 * (index + 1) / steps), 164),
                      art.palette["accent"], fade=False)


def glow_title(art, lane, cue):
    start, end = cue["start"], cue["end"]
    palette = art.palette
    words = wrap(cue["text"], art.text_width(15), 3)
    outline = ass_color(palette["accent"])
    art.text(lane, start, end, 523, 429, words, 112, palette["accent"], align=5, motion=True,
             style=f"\\bord9\\blur15\\3c&H{outline}&")
    art.text(lane + 1, start, end, 523, 429, words, 112, palette["text"], align=5, motion=True,
             style=r"\i1")


def floating_notes(art, lane, cue):
    start, end = cue["start"], cue["end"]
    palette = art.palette
    positions = [(96, 514), (542, 690), (122, 1002), (530, 1107)]
    for index, (label, (x, y)) in enumerate(zip(cue["labels"], positions)):
        reveal = start + min(0.18 * index, (end - start) * index / 5)
        art.rectangle(lane, reveal, end, (x, y, x + 399, y + 148), palette["background"], "4D")
        art.rectangle(lane + 1, reveal, end, (x, y, x + 399, y + 7), palette["accent"], "12")
        art.text(lane + 2, reveal, end, x + 26, y + 25, wrap(label, art.text_width(15), 2), 39,
                 palette["text"], motion=True)


def edit_board(art, lane, cue):
    start, end = cue["start"], cue["end"]
    palette = art.palette
    tracks = cue["labels"]
    height = 650 + 100 * len(tracks)
    art.rectangle(lane, start, end, (72, 379, 973, height), palette["background"], "07")
    art.rectangle(lane + 1, start, end, (72, 379, 973, 391), palette["accent"])
    art.text(lane + 1, start, end, 119, 435, wrap(cue["text"], art.text_width(26), 2),
             51, palette["text"], motion=True)
    for index, label in enumerate(tracks):
        y = 643 + 94 * index
        art.text(lane + 1, start, end, 122, y, wrap(label, art.text_width(13), 2), 33, palette["muted"])
        for left, right in ((410, 550), (566, 692), (708, 899)):
            shift = 13 * (index % 2)
            art.rectangle(lane + 1, start, end, (left + shift, y + 4, right + shift, y + 40),
                          palette["muted"], "62")
    steps = min(70, max(2, math.ceil((end - start) * 15)))
    for step in range(steps):
        left = start + (end - start) * step / steps
        right = start + (end - start) * (step + 1) / steps
        x = 409 + round(498 * step / (steps - 1))
        art.rectangle(lane + 3, left, right, (x, 618, x + 7, height - 18), palette["accent"], fade=False)


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def build_effects(preset, layers):
    art = Artwork(PRESETS[preset])
    parts = [f"[0:v]{VERTICAL},fps=30[v0]"]
    current = "v0"
    painters = {
        "checklist": checklist, "word-captions": word_captions, "progress": progress,
        "glow-title": glow_title, "floating-notes": floating_notes, "edit-board": edit_board,
    }
    for index, cue in enumerate(layers, 1):
        region = art.region = cue["region"]
        if cue["effect"] != "grade":
            painters.get(cue["effect"], card)(art, index * 4, cue)
            continue
        grade = f"eq={GRADES[cue['look']]}:enable='between(t,{cue['start']},{cue['end']})'"
        target = f"v{index}"
        if (region.w, region.h) == FRAME:
            parts.append(f"[{current}]{grade}[{target}]")
        else:
            parts.extend([
                f"[{current}]split[b{index}][c{index}]",
                f"[c{index}]crop={region.w}:{region.h}:{region.x}:{region.y},{grade}[d{index}]",
                f"[b{index}][d{index}]overlay={region.x}:{region.y}:shortest=1[{target}]",
            ])
        current = target
    parts.append(f"[{current}]{'ass=look.ass' if art.events else 'null'}[video]")
    return ";".join(parts), ASS_HEADER + "\n".join(art.events) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("catalog", help="List preset, placement, and effect names")
    for name in ("plan", "render"):
        command = commands.add_parser(name)
        command.add_argument("video", type=Path)
        command.add_argument("project", type=Path)
        if name == "render":
            command.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "catalog":
            print(json.dumps({"presets": list(PRESETS), "panels": list(PANELS),
                              "effects": list(FIELDS), "grades": list(GRADES)}, indent=2))
            return 0
        source, duration = input_video(args.video)
        preset, layers = parse(args.project, duration)
        filters, ass = build_effects(preset, layers)
        result = {"preset": preset, "duration_seconds": duration, "layers": [
            {"effect": cue["effect"], "start": cue["start"], "end": cue["end"],
             "pixels": vars(cue["region"])} for cue in layers
        ]}
        if args.command == "render":
            output = destination(args.output, ".mp4")
            with tempfile.TemporaryDirectory(prefix="lehari-effects-") as folder:
                work = Path(folder)
                (work / "look.ass").write_text(ass, encoding="utf-8")
                (work / "filters.txt").write_text(filters, encoding="utf-8")
                run("ffmpeg", [
                    "-nostdin", *LOCAL_INPUT, "-i", str(source),
                    "-filter_complex_threads", "1", "-filter_complex_script", "filters.txt",
                    "-map", "[video]", "-map", "0:a:0?", "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "effects.mp4",
                ], cwd=work)
                result["video"] = copy_result(work / "effects.mp4", output)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (StudioError, OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        print(f"Reel effects: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
