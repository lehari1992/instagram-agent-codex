#!/usr/bin/env python3
"""Render original LeHari motion presets against a local Reel timeline."""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from array import array
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageOps

from presets_set_a import PRESETS as SET_A
from presets_set_b import PRESETS as SET_B
from presets_set_c import PRESETS as SET_C
from presets_set_d import PRESETS as SET_D
from presets_studio import PRESETS as STUDIO
from presets_story_cues import PRESETS as STORY
from presets_ig_master_caption import PRESETS as MASTER_CAPTIONS
from presets_ig_master_cutaway import PRESETS as MASTER_CUTAWAYS
from presets_ig_master_materials import PRESETS as MASTER_MATERIALS
from presets_ig_master_optics import PRESETS as MASTER_OPTICS
from presets_ig_master_portrait import PRESETS as MASTER_PORTRAITS
from reel_brand import Brand, load_brand
from reel_motion import PROFILES
from reel_preset_canvas import PALETTES, Scene, clamp, composite_face, project_face
from reel_preset_tracking import Tracker
from reel_sound_timeline import FIELDS as SOUND_FIELDS, make_sound, write_track
from reel_studio import LOCAL_INPUT, StudioError, destination, input_video, run

PRESETS = {**SET_A, **SET_B, **SET_C, **SET_D}
MASTER = {**MASTER_CAPTIONS, **MASTER_CUTAWAYS, **MASTER_PORTRAITS, **MASTER_MATERIALS, **MASTER_OPTICS}
ALL_PRESETS = {**PRESETS, **STUDIO, **STORY, **MASTER}
LOOK_KEYS = {"typography", "motion", "depth"}
TYPOGRAPHY = ("classic", "reference")
MOTION = ("off", *PROFILES)
PANELS = {
    "full": (0, 0, 1, 1), "top": (0, 0, 1, .5), "bottom": (0, .5, 1, .5),
    "left": (0, 0, .5, 1), "right": (.5, 0, .5, 1),
}
IMAGE_FORMATS = {".png", ".jpeg", ".jpg", ".webp", ".bmp"}
VIDEO_FORMATS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
ASSET_RATE = 12
ALLOWED = {"effect", "start", "end", "when", "duration", "occurrence", "lead", "panel", "region", "palette",
           "text", "title", "subtitle", "labels", "value", "points", "assets", "retime", "speed", "sfx", *LOOK_KEYS}


@dataclass
class Layer:
    slug: str
    start: float
    end: float
    box: tuple
    palette: str
    title: str
    subtitle: str
    labels: tuple
    value: float | None
    points: tuple
    assets: tuple
    speed: float | None = None
    typography: str = "classic"
    motion: str = "off"
    depth: float = 0
    brand: Brand | None = None

    @property
    def effect(self):
        return ALL_PRESETS[self.slug]


def number(value, field):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise StudioError(f"{field} needs a finite number.")
    return value


def text_field(value, field, maximum=120):
    if not isinstance(value, str) or len(value) > maximum or any(ord(c) < 32 and c != "\n" for c in value):
        raise StudioError(f"{field} needs up to {maximum} readable characters.")
    return value.strip()


def fixed_list(data, field, maximum):
    if not isinstance(data, list) or len(data) > maximum:
        raise StudioError(f"{field} needs an array with at most {maximum} items.")
    return data


def region(cue, default, width, height):
    if "region" in cue:
        if "panel" in cue:
            raise StudioError("Choose panel or region for a preset.")
        parts = fixed_list(cue["region"], "region", 4)
        if len(parts) != 4:
            raise StudioError("Use region [x, y, width, height].")
        x, y, w, h = (number(item, "region coordinate") for item in parts)
        if min(x, y) < 0 or min(w, h) < 0.12 or x + w > 1.0000001 or y + h > 1.0000001:
            raise StudioError("Keep the region inside the frame, at least 12% of each side.")
    else:
        panel = cue.get("panel", default)
        if not isinstance(panel, str) or panel not in PANELS:
            raise StudioError("Choose full, top, bottom, left, or right.")
        x, y, w, h = PANELS[panel]
    return tuple(round(unit * side) for unit, side in ((x, width), (y, height), (x + w, width), (y + h, height)))


def clean_words(value):
    if not isinstance(value, str):
        return []
    normalized = unicodedata.normalize("NFKD", value.casefold())
    without_accents = "".join(c for c in normalized if not unicodedata.combining(c))
    return re.findall(r"[^\W_]+", without_accents, re.UNICODE)


def inventory(path):
    if path is None:
        return []
    content = json.loads(path.read_text(encoding="utf-8-sig"))
    segments = content.get("segments") if isinstance(content, dict) else content
    if not isinstance(segments, list):
        raise StudioError("The transcript needs its timecoded segment list.")
    words = []
    for segment in segments:
        for entry in segment.get("words", ()) if isinstance(segment, dict) else ():
            if not isinstance(entry, dict) or type(entry.get("start")) not in (int, float):
                continue
            start = entry["start"]
            if math.isfinite(start) and start >= 0:
                words.extend((token, start) for token in clean_words(entry.get("text", entry.get("word"))))
    return sorted(words, key=lambda entry: entry[1])


def phrase_start(phrase, occurrence, timed_words):
    tokens = clean_words(phrase)
    if not tokens or type(occurrence) is not int or occurrence < 1:
        raise StudioError("Use a spoken phrase and a positive occurrence.")
    if not timed_words:
        raise StudioError("Spoken phrase timing needs a transcript with word timestamps.")
    all_tokens = [value for value, _ in timed_words]
    matches = [timed_words[index][1] for index in range(len(all_tokens) - len(tokens) + 1)
               if all_tokens[index:index + len(tokens)] == tokens]
    if occurrence > len(matches):
        raise StudioError(f"Could not find occurrence {occurrence} of the selected phrase.")
    return matches[occurrence - 1]


def time_range(cue, timed_words, length):
    if "when" in cue:
        if "start" in cue or "end" in cue:
            raise StudioError("Use when + duration or start + end.")
        lead = number(cue.get("lead", 0), "lead")
        if not -2 <= lead <= 2:
            raise StudioError("Lead needs to be within two seconds.")
        begin = max(0, phrase_start(cue["when"], cue.get("occurrence", 1), timed_words) - lead)
        end = min(length, begin + number(cue.get("duration"), "duration"))
    else:
        if {"duration", "occurrence", "lead"} & cue.keys():
            raise StudioError("Use duration, occurrence, and lead with when.")
        begin = number(cue.get("start"), "start")
        end = number(cue.get("end"), "end")
    if begin < 0 or end - begin < .07999 or end > length + .04:
        raise StudioError("Each effect needs at least 0.08 seconds within the input cut.")
    return begin, min(end, length)


def local_asset(folder, supplied):
    descriptor = {"file": supplied} if isinstance(supplied, str) else supplied
    if not isinstance(descriptor, dict) or not {"file"} <= descriptor.keys() or descriptor.keys() - {"file", "in"}:
        raise StudioError("Each asset is a local filename or an object with file and optional in.")
    filename = text_field(descriptor["file"], "asset file", 1000)
    seek = number(descriptor.get("in", 0), "asset in")
    path = (folder / filename).expanduser().resolve(strict=True)
    if path.suffix.lower() not in IMAGE_FORMATS | VIDEO_FORMATS or not path.is_file() or seek < 0:
        raise StudioError("Choose a readable local image or video and a nonnegative seek.")
    return path, seek


def look_fields(data, defaults):
    typography = data.get("typography", defaults[0])
    motion = data.get("motion", defaults[1])
    depth = number(data.get("depth", defaults[2]), "depth")
    if typography not in TYPOGRAPHY or motion not in MOTION or not 0 <= depth <= 1:
        raise StudioError("Choose classic or reference typography, a supported motion profile, and depth from 0 to 1.")
    return typography, motion, depth


def layer_sounds(values, begin, end):
    for entry in fixed_list(values, "layer sfx", 10):
        if not isinstance(entry, dict) or entry.keys() - (SOUND_FIELDS | {"offset"}):
            raise StudioError("A layer sound takes sound, offset, gain_db, and optional duration.")
        offset = number(entry.get("offset", 0), "sound offset")
        if not 0 <= offset < end - begin:
            raise StudioError("A layer sound must start inside the layer.")
        yield make_sound(entry, begin + offset)


def project_sounds(values, words, length):
    for entry in fixed_list(values, "project sfx", 160):
        if not isinstance(entry, dict) or entry.keys() - (SOUND_FIELDS | {"at", "when", "offset", "occurrence"}):
            raise StudioError("A project sound takes sound, at or when, and optional offset, gain_db, and duration.")
        if "when" in entry and "at" not in entry:
            timing = phrase_start(entry["when"], entry.get("occurrence", 1), words)
        elif "when" not in entry and "occurrence" not in entry:
            timing = number(entry.get("at"), "sound at")
        else:
            raise StudioError("Choose a single sound anchor, at or when.")
        offset = number(entry.get("offset", 0), "sound offset")
        position = timing + offset
        if not 0 <= position < length or not -5 <= offset <= 5:
            raise StudioError("A sound must start inside the clip, with an offset within five seconds.")
        yield make_sound(entry, position)


def load_project(project, length, width, height, *, brand=None):
    data = json.loads(project.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.keys() - {"palette", "panel", "transcript", "layers", "sfx", "brand", *LOOK_KEYS}:
        raise StudioError("Use palette, panel, brand, transcript, layers, sfx, or the typography, motion, and depth settings.")
    if brand is None and "brand" in data:
        filename = text_field(data["brand"], "brand profile path", 1024)
        if not filename or Path(filename).is_absolute():
            raise StudioError("Use a brand profile path relative to the project JSON or pass --brand.")
        brand = project.parent / filename
    profile = load_brand(Path(brand).expanduser()) if brand is not None else None
    default_palette = data.get("palette", "lehari")
    default_panel = data.get("panel", "full")
    if default_palette not in PALETTES or default_panel not in PANELS:
        raise StudioError("Choose a known default palette and panel.")
    default_look = look_fields(data, ("classic", "off", 0))
    words = inventory((project.parent / data["transcript"]).resolve()) if "transcript" in data else []
    sounds = list(project_sounds(data.get("sfx", []), words, length))
    layers = []
    for cue in fixed_list(data.get("layers", []), "layers", 160):
        if not isinstance(cue, dict) or cue.keys() - ALLOWED or cue.get("effect") not in ALL_PRESETS:
            raise StudioError("Each layer needs a known effect and supported fields.")
        name = cue["effect"]
        begin, end = time_range(cue, words, length)
        if "title" in cue and "text" in cue:
            raise StudioError("Use title or text as the primary text field.")
        palette = cue.get("palette", default_palette)
        if palette not in PALETTES:
            raise StudioError("Choose an available LeHari palette.")
        retime = cue.get("retime", True)
        if type(retime) is not bool or (name != "speed-ramp" and {"retime", "speed"} & cue.keys()):
            raise StudioError("retime and speed apply only to speed-ramp.")
        speed = number(cue.get("speed", 4), "speed") if name == "speed-ramp" and retime else None
        if speed is not None and (not 1 <= speed <= 4 or end - begin < .35):
            raise StudioError("A time ramp needs at least 0.35 seconds and an end speed between 1 and 4.")
        value = number(cue["value"], "value") if "value" in cue else None
        points = tuple(number(pt, "point") for pt in fixed_list(cue.get("points", []), "points", 64))
        labels = tuple(text_field(x, "label", 60) for x in fixed_list(cue.get("labels", []), "labels", 12))
        assets = tuple(local_asset(project.parent, x) for x in fixed_list(cue.get("assets", []), "assets", 12))
        reference_default = name in STUDIO or name in STORY or name in MASTER
        inherited = ("reference", *default_look[1:]) if reference_default and "typography" not in data else default_look
        typography, motion, depth = look_fields(cue, inherited)
        layers.append(Layer(name, begin, end, region(cue, default_panel, width, height), palette,
                            text_field(cue.get("title", cue.get("text", "")), "title"),
                            text_field(cue.get("subtitle", ""), "subtitle"), labels, value, points, assets, speed,
                            typography, motion, depth, profile))
        sounds.extend(layer_sounds(cue.get("sfx", []), begin, end))
    if not layers and not sounds:
        raise StudioError("Add at least one visual or sound effect.")
    ramps = sorted((c for c in layers if c.speed is not None), key=lambda c: c.start)
    if any(right.start < left.end - .0001 for left, right in zip(ramps, ramps[1:])):
        raise StudioError("Time-remapping windows must not overlap.")
    return layers, sorted(sounds, key=lambda event: event.start)


def load_plan(project, length, width, height, *, brand=None):
    return load_project(project, length, width, height, brand=brand)[0]


@lru_cache(maxsize=72)
def read_picture(path):
    with Image.open(path) as opened:
        pic = ImageOps.exif_transpose(opened)
        pic.thumbnail((720, 1280), Image.Resampling.LANCZOS)
        return pic.convert("RGBA")


def asset_bank(layers, work):
    durations = {}
    for cue in layers:
        for asset in cue.assets:
            durations[asset] = max(durations.get(asset, 0), cue.end - cue.start)
    bank = {}
    for index, (asset, duration) in enumerate(durations.items()):
        path, seek = asset
        if path.suffix.lower() in IMAGE_FORMATS:
            read_picture(path)
            bank[asset] = (path,)
            continue
        folder = work / f"asset-{index}"
        folder.mkdir()
        # Keep visual playback for up to 15 seconds per supporting clip.
        run("ffmpeg", [
            "-nostdin", *LOCAL_INPUT, "-ss", str(seek), "-i", str(path), "-t", str(min(15, duration)),
            "-an", "-vf", f"fps={ASSET_RATE},scale=540:960:force_original_aspect_ratio=decrease",
            "-q:v", "4", "-threads", "1", str(folder / "%04d.jpg"),
        ])
        frames = tuple(sorted(folder.glob("*.jpg")))
        if not frames:
            raise StudioError(f"No video frames found after the requested offset in {path.name}.")
        bank[asset] = frames
    return bank


def has_audio(source):
    result = run("ffprobe", [
        *LOCAL_INPUT, "-select_streams", "a:0", "-show_entries", "stream=index",
        "-of", "csv=p=0", str(source),
    ])
    return bool(result.strip())


def actual_waveform(source, cue):
    proc = subprocess.run([
        "ffmpeg", "-v", "error", "-nostdin", *LOCAL_INPUT, "-ss", str(cue.start),
        "-i", str(source), "-t", str(min(30, cue.end - cue.start)), "-map", "0:a:0",
        "-ac", "1", "-ar", "4000", "-f", "s16le", "-",
    ], check=True, capture_output=True)
    samples = array("h")
    samples.frombytes(proc.stdout)
    if sys.byteorder != "little":
        samples.byteswap()
    width = max(1, math.ceil(len(samples) / 96))
    chunks = [samples[start:start + width] for start in range(0, len(samples), width)]
    return tuple(min(1, (sum(y * y for y in chunk) / len(chunk)) ** .5 / 6500) for chunk in chunks)


def draw_frame(original, index, rate, layers, bank, tracker, pauses, sound):
    elapsed = index / rate
    active = [(n, item) for n, item in enumerate(layers) if item.start <= elapsed + 1e-8 < item.end]
    if not active:
        return original
    need_matte = any(cue.effect.matte or cue.depth > 0 for _, cue in active)
    need_face = need_matte or any(cue.effect.track for _, cue in active)
    face, matte = tracker.update(original, index, need_face=need_face, need_matte=need_matte)
    final = original.copy()
    for n, cue in active:
        relative = elapsed - cue.start
        current = final.crop(cue.box)
        pauses.setdefault(n, current)
        assets = [read_picture(bank[asset][min(int(relative * ASSET_RATE), len(bank[asset]) - 1)])
                  for asset in cue.assets]
        palette = PALETTES[cue.palette]
        fonts = None
        if cue.brand is not None:
            palette = {**palette, **cue.brand.colors}
            fonts = cue.brand.fonts
        scene = Scene(current, p=relative / (cue.end - cue.start), seconds=relative,
                      duration=cue.end - cue.start, index=max(0, round(relative * rate)), palette=palette,
                      title=cue.title, subtitle=cue.subtitle, labels=cue.labels, value=cue.value, points=cue.points,
                      images=assets, face=project_face(face, cue.box, original.size),
                      matte=matte.crop(cue.box) if matte is not None and (cue.effect.matte or cue.depth) else None,
                      waveform=sound.get(n, ()), pause_frame=pauses[n],
                      typography=cue.typography, motion=cue.motion, depth=cue.depth, fps=rate, fonts=fonts)
        cue.effect.draw(scene)
        final.paste(scene.finish(), cue.box[:2])
        if scene.reframed:
            face = composite_face(face, scene.face, cue.box, original.size)
            if matte is not None:
                local_matte = scene.matte
                if local_matte is None:
                    local_matte = scene.reframe_matte(matte.crop(cue.box))
                if cue.box == (0, 0, *original.size):
                    matte = local_matte
                else:
                    matte = matte.copy()
                    matte.paste(local_matte, cue.box[:2])
    return final


def ffmpeg_process(args, log, *, reading=False):
    return subprocess.Popen(
        ["ffmpeg", "-v", "error", "-nostdin", *args],
        stdin=subprocess.DEVNULL if reading else subprocess.PIPE,
        stdout=subprocess.PIPE if reading else subprocess.DEVNULL,
        stderr=log,
    )


def stop_process(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def audio_args(audio, sound_track, duration):
    if sound_track is None:
        return [], ["-map", "1:a:0?", *(["-af", "apad", "-shortest"] if audio else [])]
    picture_end = f"{duration:.9f}"
    pad = f"apad=whole_dur={picture_end}"
    trim = f"atrim=duration={picture_end}"
    if audio:
        mix = (f"[1:a:0]{pad}[voice];[voice][2:a:0]"
               "amix=inputs=2:duration=first:normalize=0:dropout_transition=0,"
               f"alimiter=limit=0.94:level=0:latency=1,{trim}[program]")
    else:
        mix = f"[2:a:0]{pad},{trim}[program]"
    return [*LOCAL_INPUT, "-i", str(sound_track)], ["-filter_complex", mix, "-map", "[program]", "-shortest"]


def encode_frames(source, output, layers, size, rate, work, tracker, audio, sound_track=None, duration=None):
    width, height = size
    bank = asset_bank(layers, work)
    sound = {n: actual_waveform(source, cue) for n, cue in enumerate(layers) if audio and cue.effect.audio}
    color = f"fps={rate},scale={width}:{height}:force_original_aspect_ratio=increase:force_divisible_by=2," \
            f"crop={width}:{height},setsar=1"
    sound_inputs, sound_filters = audio_args(audio, sound_track, duration)
    with (work / "decoder.log").open("w+b") as in_log, (work / "encoder.log").open("w+b") as out_log:
        reader = ffmpeg_process([
            *LOCAL_INPUT, "-threads", "2", "-i", str(source), "-map", "0:V:0",
            "-vf", color, "-threads", "1", "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ], in_log, reading=True)
        try:
            writer = ffmpeg_process([
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(rate), "-i", "-",
                *LOCAL_INPUT, "-threads", "2", "-i", str(source), *sound_inputs, "-map", "0:v:0",
                *sound_filters,
                "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k",
                "-map_metadata", "-1", "-movflags", "+faststart", str(output),
            ], out_log)
            try:
                frame_bytes = width * height * 3
                pauses = {}
                index = 0
                while data := reader.stdout.read(frame_bytes):
                    if len(data) != frame_bytes:
                        raise StudioError("FFmpeg returned an incomplete source frame.")
                    elapsed = index / rate + 1e-8
                    if any(cue.start <= elapsed < cue.end for cue in layers):
                        frame = Image.frombytes("RGB", size, data)
                        data = draw_frame(frame, index, rate, layers, bank, tracker, pauses, sound).tobytes()
                    writer.stdin.write(data)
                    index += 1
                writer.stdin.close()
                if reader.wait() or writer.wait() or index == 0:
                    raise StudioError("FFmpeg could not decode or encode the complete Reel.")
            except (BrokenPipeError, StudioError) as error:
                out_log.seek(0)
                in_log.seek(0)
                details = (out_log.read() + in_log.read()).decode("utf-8", errors="replace").strip()
                raise StudioError(f"{error} {details}".strip()) from error
            finally:
                stop_process(writer)
        finally:
            stop_process(reader)
    read_picture.cache_clear()


def plan_ramps(layers, length):
    previous = 0.
    out = []
    for cue in sorted((item for item in layers if item.speed is not None and item.speed > 1), key=lambda c: c.start):
        if cue.start - previous >= .001:
            out.append((previous, cue.start, 1.))
        parts = min(10, max(3, round((cue.end - cue.start) * 7)))
        step = (cue.end - cue.start) / parts
        for n in range(parts):
            ratio = 1 + (cue.speed - 1) * ((n + .5) / parts) ** 1.55
            out.append((cue.start + n * step, cue.start + (n + 1) * step, ratio))
        previous = cue.end
    if length - previous >= .001:
        out.append((previous, length, 1.))
    return out


def tempo(rate):
    # Splitting high ratios into factors <= 2 keeps atempo in non-skipping mode.
    factors = []
    while rate > 2:
        factors.append("atempo=2")
        rate /= 2
    factors.append(f"atempo={rate:.8f}")
    return ",".join(factors)


def apply_ramps(source, output, layers, length, audio, rate, work):
    segments = plan_ramps(layers, length)
    filters, pads = [], []
    for n, (begin, end, speed) in enumerate(segments):
        filters.append(f"[0:v]trim=start={begin:.7f}:end={end:.7f},setpts=(PTS-STARTPTS)/{speed:.7f}[v{n}]")
        pads.append(f"[v{n}]")
        if audio:
            filters.append(f"[0:a]atrim=start={begin:.7f}:end={end:.7f},asetpts=PTS-STARTPTS,"
                           f"{tempo(speed)}[a{n}]")
            pads.append(f"[a{n}]")
    filters.append(f"{''.join(pads)}concat=n={len(segments)}:v=1:a={int(audio)}[ramp]"
                   + ("[sound]" if audio else ""))
    filters.append(f"[ramp]fps={rate}[video]")
    graph = work / "ramp.txt"
    graph.write_text(";".join(filters), encoding="utf-8")
    run("ffmpeg", [
        "-nostdin", *LOCAL_INPUT, "-threads", "2", "-i", str(source),
        "-filter_complex_threads", "2", "-filter_complex_script", str(graph),
        "-map", "[video]", *(["-map", "[sound]"] if audio else []),
        "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(output),
    ])


def describe(name, effect):
    return {"effect": name, "name": effect.name, "category": effect.category, "use": effect.use,
            "needs": list(effect.needs), "best_timing": effect.timing, "check": effect.caveat,
            "face_tracking": effect.track, "person_matte": effect.matte, "audio_waveform": effect.audio}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    catalog = commands.add_parser("catalog")
    catalog.add_argument("--effect", choices=ALL_PRESETS)
    catalog.add_argument("--all", action="store_true", help="include the Studio, story, and IG Master presets")
    story = commands.add_parser("story", help="suggest graphics and sounds from a word-timestamp transcript")
    story.add_argument("video", type=Path)
    story.add_argument("transcript", type=Path)
    story.add_argument("output", type=Path)
    story.add_argument("--brand", type=Path, help="use a saved brand profile JSON")
    for name in ("plan", "render"):
        task = commands.add_parser(name)
        task.add_argument("video", type=Path)
        task.add_argument("project", type=Path)
        task.add_argument("--brand", type=Path, help="override the project's brand profile JSON")
        task.add_argument("--width", type=int, choices=(360, 540, 720, 1080), default=1080)
        task.add_argument("--fps", type=int, choices=(24, 30, 60), default=30)
        if name == "render":
            task.add_argument("output", type=Path)
            task.add_argument("--matte-model", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "catalog":
            output = describe(args.effect, ALL_PRESETS[args.effect]) if args.effect else [
                describe(name, effect) for name, effect in (ALL_PRESETS if args.all else PRESETS).items()
            ]
        elif args.command == "story":
            from reel_story_cues import suggest_story_cues

            _, seconds = input_video(args.video)
            words = inventory(args.transcript.expanduser().resolve(strict=True))
            if not words:
                raise StudioError("Choose a transcript with word timestamps on the input video's clock.")
            file = destination(args.output, ".json")
            document = {"typography": "reference"}
            if args.brand is not None:
                brand_path = args.brand.expanduser().resolve(strict=True)
                profile = load_brand(brand_path)
                cues = suggest_story_cues(words, seconds, intensity=profile.intensity)
                try:
                    document["brand"] = Path(os.path.relpath(brand_path, file.parent)).as_posix()
                except ValueError as error:
                    raise StudioError("Save the story manifest and brand profile on the same drive.") from error
            else:
                cues = suggest_story_cues(words, seconds)
            document["layers"] = cues
            with file.open("x", encoding="utf-8") as stream:
                json.dump(document, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            output = {"project": str(file), "suggestions": len(cues)}
        else:
            source, seconds = input_video(args.video)
            size = (args.width, args.width * 16 // 9)
            layers, sounds = load_project(args.project.expanduser().resolve(strict=True), seconds, *size,
                                          brand=args.brand)
            output = {"source_duration_seconds": seconds, "width": size[0], "height": size[1], "fps": args.fps,
                      "layers": [{"effect": item.slug, "start": item.start, "end": item.end, "pixels": item.box,
                                  "assets": len(item.assets), "end_speed": item.speed,
                                  "typography": item.typography, "motion": item.motion, "depth": item.depth}
                                 for item in layers],
                      "sfx": [asdict(event) for event in sounds]}
            if args.command == "render":
                file = destination(args.output, ".mp4")
                tracker = Tracker(args.matte_model, rate=args.fps)
                audio = has_audio(source)
                with tempfile.TemporaryDirectory(prefix=".lehari-presets-", dir=file.parent) as tmp:
                    work = Path(tmp)
                    staged = work / "composed.mp4"
                    sound_track = write_track(work / "effects.wav", sounds, seconds) if sounds else None
                    encode_frames(source, staged, layers, size, args.fps, work, tracker, audio, sound_track, seconds)
                    if any(item.speed is not None and item.speed > 1 for item in layers):
                        retimed = work / "retimed.mp4"
                        apply_ramps(staged, retimed, layers, seconds, audio or bool(sounds), args.fps, work)
                        staged = retimed
                    os.link(staged, file)
                output.update({"video": str(file), "tracking": tracker.backend})
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except (OSError, StudioError, TypeError, ValueError, KeyError, OverflowError, subprocess.SubprocessError) as error:
        print(f"LeHari presets: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
