#!/usr/bin/env python3
"""Keep presenter audio while swapping example footage in an adjacent panel."""

import argparse
import json
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from reel_studio import StudioError, copy_result, destination, run
from reel_timeline import (
    FPS, HEIGHT, IMAGE_EXTENSIONS, VIDEO_EXTENSIONS, WIDTH, Asset, clock,
    frame_number, input_args, local_file, option, probe, seconds, settings, sound_filters,
)

OPPOSITE = {"top": "bottom", "bottom": "top", "left": "right", "right": "left"}
NEUTRAL = "0x151B28"


@dataclass(frozen=True)
class Panel:
    asset: Asset
    at: int
    source_in: float
    frames: int
    fit: str
    anchor: tuple[float, float]


@dataclass(frozen=True)
class Split:
    presenter: Panel
    examples: list[Panel]
    position: str
    gap: str

    @property
    def vertical(self):
        return self.position in ("top", "bottom")

    @property
    def width(self):
        return WIDTH if self.vertical else WIDTH // 2

    @property
    def height(self):
        return HEIGHT // 2 if self.vertical else HEIGHT


def anchors(entry, default):
    value = entry.get("anchor", default)
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise StudioError("anchor needs [horizontal, vertical] values from 0 to 1.")
    return tuple(seconds({"anchor": item}, "anchor", None, 0, 1) for item in value)


def read_presenter(folder, entry):
    settings(entry, {"file", "in", "out", "fit", "anchor"}, "Presenter")
    asset = probe(local_file(folder, entry, VIDEO_EXTENSIONS))
    if asset.video is None:
        raise StudioError("The presenter file needs a video track.")
    source_in = seconds(entry, "in", 0, 0, asset.length)
    source_out = seconds(entry, "out", asset.length, source_in, asset.length)
    frames = frame_number(source_out - source_in)
    if frames < 3 * FPS:
        raise StudioError("The trimmed presenter clip must run for at least three seconds.")
    return Panel(asset, 0, source_in, frames, option(entry, "fit", "cover", {"contain", "cover"}),
                 anchors(entry, (0.5, 0.30)))


def read_example(folder, entry, total):
    settings(entry, {"file", "start", "end", "in", "fit", "anchor"}, "Example")
    asset = probe(local_file(folder, entry, VIDEO_EXTENSIONS | IMAGE_EXTENSIONS))
    if asset.video is None:
        raise StudioError(f"{asset.path.name} needs a video track.")
    start = seconds(entry, "start", None, 0, total / FPS)
    end = seconds(entry, "end", None, start, total / FPS)
    first, last = frame_number(start), frame_number(end)
    frames = last - first
    if frames < 1:
        raise StudioError("An example must occupy at least one frame.")
    source_in = seconds(entry, "in", 0, 0, asset.length)
    if asset.image and source_in:
        raise StudioError("A still image can only start at 0 in its source file.")
    if not asset.image and source_in + frames / FPS > asset.length + 0.5 / FPS:
        raise StudioError(f"The source cut extends beyond {asset.path.name}.")
    return Panel(asset, first, source_in, frames, option(entry, "fit", "contain", {"contain", "cover"}),
                 anchors(entry, (0.5, 0.5)))


def read_plan(manifest):
    manifest = manifest.expanduser().resolve(strict=True)
    entry = settings(json.loads(manifest.read_text(encoding="utf-8")),
                     {"presenter", "top", "examples", "position", "gap"}, "Split edit")
    position = option(entry, "position", "top", OPPOSITE)
    if "top" in entry and ("examples" in entry or position != "top"):
        raise StudioError("Use examples for adjustable layouts. The top key is only for the top layout.")
    items = entry.get("examples", entry.get("top", []))
    if not isinstance(items, list):
        raise StudioError("examples needs a list of time ranges.")
    presenter = read_presenter(manifest.parent, entry.get("presenter"))
    examples = sorted((read_example(manifest.parent, item, presenter.frames) for item in items),
                      key=lambda panel: panel.at)
    for current, following in zip(examples, examples[1:]):
        if current.at + current.frames > following.at:
            raise StudioError("Example time ranges must not overlap.")
    return Split(presenter, examples, position, option(entry, "gap", "neutral", {"neutral", "presenter"}))


def summary(split):
    return {
        "duration_seconds": round(split.presenter.frames / FPS, 3),
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "panes": {
            "presenter": OPPOSITE[split.position], "examples": split.position,
            "width": split.width, "height": split.height,
        },
        "audio": "presenter" if split.presenter.asset.audio is not None else "silent",
        "gap": split.gap,
        "examples": [
            {"file": example.asset.path.name, "start": round(example.at / FPS, 3),
             "end": round((example.at + example.frames) / FPS, 3),
             "source_in": example.source_in, "fit": example.fit}
            for example in split.examples
        ],
    }


def panel_filters(panel, width, height):
    if panel.fit == "contain":
        geometry = (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color={NEUTRAL}"
        )
    else:
        anchor_x, anchor_y = panel.anchor
        geometry = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase:force_divisible_by=2,"
            f"crop={width}:{height}:(iw-ow)*{anchor_x:.6f}:(ih-oh)*{anchor_y:.6f}"
        )
    return (
        f"setpts=PTS-STARTPTS,fps={FPS},scale=max(2\\,round(iw*sar/2)*2):ih,setsar=1,"
        f"{geometry},setsar=1,format=yuv420p,"
        f"tpad=stop_mode=clone:stop_duration={clock(panel.frames)},trim=end_frame={panel.frames},"
        f"setpts=N/({FPS}*TB)"
    )


def create_graph(split):
    presenter = split.presenter
    inputs = input_args(presenter.asset, presenter.source_in)
    width, height = split.width, split.height
    core = f"[0:{presenter.asset.video}]{panel_filters(presenter, width, height)}"
    if split.gap == "presenter":
        graph = [f"{core},split=2[speaker][base]"]
    else:
        graph = [
            f"{core}[speaker]",
            f"color=c={NEUTRAL}:s={width}x{height}:r={FPS}:d={clock(presenter.frames)}[base]",
        ]
    upper = "[base]"
    for index, panel in enumerate(split.examples, 1):
        inputs += input_args(panel.asset, panel.source_in)
        graph.append(f"[{index}:{panel.asset.video}]{panel_filters(panel, width, height)},"
                     f"setpts=PTS+{panel.at}/({FPS}*TB)[item{index}]")
        graph.append(f"{upper}[item{index}]overlay=eof_action=pass:repeatlast=0:"
                     f"enable='gte(n,{panel.at})*lt(n,{panel.at + panel.frames})'[panel{index}]")
        upper = f"[panel{index}]"

    first, second = (upper, "[speaker]") if split.position in ("top", "left") else ("[speaker]", upper)
    stack = "vstack" if split.vertical else "hstack"
    graph.append(f"{first}{second}{stack}=inputs=2:shortest=1[video]")
    audio = []
    if presenter.asset.audio is not None:
        graph.append(f"[0:{presenter.asset.audio}]{sound_filters(presenter.frames, 0)}[audio]")
        audio = ["-map", "[audio]", "-c:a", "aac", "-b:a", "192k"]
    return inputs, ";".join(graph), audio


def render(split, path):
    output = destination(path, ".mp4")
    inputs, graph, audio = create_graph(split)
    with tempfile.TemporaryDirectory(prefix="lehari-split-") as folder:
        video = Path(folder) / "reel.mp4"
        run("ffmpeg", [
            "-nostdin", *inputs, "-filter_complex_threads", "2", "-filter_complex", graph,
            "-map", "[video]", *audio, "-t", clock(split.presenter.frames), "-r", str(FPS),
            "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video),
        ])
        return {"video": copy_result(video, output), **summary(split)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="Check panel placement and timings")
    plan.add_argument("manifest", type=Path)
    renderer = commands.add_parser("render", help="Render a split Reel locally")
    renderer.add_argument("manifest", type=Path)
    renderer.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        split = read_plan(args.manifest)
        result = render(split, args.output) if args.command == "render" else summary(split)
        print(json.dumps(result, indent=2))
    except (StudioError, OSError, ValueError, KeyError, OverflowError) as error:
        print(f"Reel split: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
