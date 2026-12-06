#!/usr/bin/env python3
"""Render comparable on-screen hook variants from one finished local video."""

import argparse
import copy
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

from reel_studio import LOCAL_INPUT, StudioError, input_video, run


class VariantError(Exception):
    pass


def slug(value, maximum, field):
    if not re.fullmatch(rf"[a-z0-9][a-z0-9-]{{0,{maximum - 1}}}", value):
        raise VariantError(f"{field} must use 1 to {maximum} lowercase letters, numbers or hyphens.")
    return value


def variant_hooks(entries):
    if not 2 <= len(entries) <= 6:
        raise VariantError("Supply two to six --hook entries.")
    hooks = {}
    normalized = set()
    for label, text in entries:
        slug(label, 20, "Hook label")
        wording = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
        if not wording:
            raise VariantError("Each hook needs visible text.")
        if label in hooks or wording in normalized:
            raise VariantError("Each hook needs a unique label and distinct wording.")
        hooks[label] = text.strip()
        normalized.add(wording)
    return hooks


def read_effects(args, duration):
    if args.base_edit is None:
        if args.headline_layer is not None:
            raise VariantError("--headline-layer requires --base-edit.")
        start = 0 if args.start is None else args.start
        end = 3 if args.end is None else args.end
        edit = {"preset": args.preset or "lehari", "layers": [
            {"effect": "headline", "start": start, "end": end, "text": ""},
        ]}
    else:
        if any(value is not None for value in (args.start, args.end, args.preset)):
            raise VariantError("--base-edit supplies the timing and preset for the variants.")
        edit = json.loads(args.base_edit.expanduser().read_text(encoding="utf-8"))
    if not isinstance(edit, dict) or not isinstance(edit.get("layers"), list):
        raise VariantError("The effect edit needs an object containing a layers array.")
    headlines = [
        index for index, layer in enumerate(edit["layers"])
        if isinstance(layer, dict) and layer.get("effect") == "headline"
    ]
    selected = args.headline_layer
    if selected is None and len(headlines) == 1:
        selected = headlines[0]
    if selected not in headlines:
        raise VariantError("Supply one headline layer, or select one with --headline-layer INDEX.")
    layer = edit["layers"][selected]
    start, end = layer.get("start"), layer.get("end")
    if (
        type(start) not in (int, float) or type(end) not in (int, float)
        or not 0 <= start < end <= duration or end - start < 0.2
    ):
        raise VariantError("The headline needs at least 0.2 seconds within the video.")
    return edit, selected, start, end


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def output_directory(path):
    candidate = path.expanduser().absolute()
    if candidate.exists() or candidate.is_symlink():
        raise VariantError("Choose a new output directory. Existing paths are kept.")
    parent = candidate.parent.resolve(strict=True)
    if not parent.is_dir():
        raise VariantError("The output directory's parent must already exist.")
    return parent / candidate.name


def snapshot_video(path, directory):
    source = path.expanduser().resolve(strict=True)
    if not source.is_file():
        raise VariantError("Choose a local video file.")
    original = source.stat()
    snapshot = directory / ("base" + source.suffix.lower())
    shutil.copyfile(source, snapshot)
    latest = source.stat()
    if (original.st_size, original.st_mtime_ns) != (latest.st_size, latest.st_mtime_ns):
        raise VariantError("The base file changed while it was being copied. Use a completed edit.")
    snapshot, duration = input_video(snapshot)
    return source.name, snapshot, duration


def render_variant(renderer, snapshot, edit, layer, experiment, label, hook, preview_at, directory):
    stem = f"{experiment}-{label}"
    plan_path = directory / f"{stem}.effects.json"
    video_path = directory / f"{stem}.mp4"
    preview_path = directory / f"{stem}.png"
    plan = copy.deepcopy(edit)
    plan["layers"][layer]["text"] = hook
    write_json(plan_path, plan)
    completed = subprocess.run(
        [sys.executable, "-B", str(renderer), "render", str(snapshot), str(plan_path), str(video_path)],
        capture_output=True, text=True, stdin=subprocess.DEVNULL,
    )
    if completed.returncode:
        raise VariantError(f"Variant {label} failed to render. {completed.stderr.strip()}")
    _, duration = input_video(video_path)
    run("ffmpeg", [
        "-nostdin", *LOCAL_INPUT, "-ss", f"{preview_at:.6f}", "-i", str(video_path),
        "-map", "0:v:0", "-frames:v", "1", "-an", "-vf", "scale=480:-2",
        "-threads", "1", str(preview_path),
    ])
    if not preview_path.is_file():
        raise VariantError(f"Could not extract the preview for {label}.")
    return {
        "key": stem, "variant": label, "hook": hook, "duration_seconds": duration,
        "video": video_path.name, "preview": preview_path.name, "edit": plan_path.name,
        "video_sha256": file_hash(video_path),
    }


def export_results(directory, output):
    output.mkdir(mode=0o700)
    try:
        directory.rename(output / "comparison")
    except OSError:
        output.rmdir()
        raise
    return output / "comparison" / "experiment.json"


def compare(args):
    experiment = slug(args.experiment, 32, "Experiment name")
    hooks = variant_hooks(args.hook)
    output = output_directory(args.output)
    renderer = Path(__file__).resolve().with_name("reel_effects.py")
    if not renderer.is_file():
        raise VariantError("The Reel effects renderer must be installed beside this command.")
    with tempfile.TemporaryDirectory(prefix=".lehari-variants-", dir=output.parent) as temporary:
        work = Path(temporary)
        comparison = work / "comparison"
        comparison.mkdir()
        name, snapshot, duration = snapshot_video(args.video, work)
        edit, layer, start, end = read_effects(args, duration)
        preview_at = start + (end - start) / 2
        variants = [
            render_variant(renderer, snapshot, edit, layer, experiment, label, hook, preview_at, comparison)
            for label, hook in hooks.items()
        ]
        durations = [variant["duration_seconds"] for variant in variants]
        if max(durations) - min(durations) > 1 / 30 + 0.001:
            raise VariantError("The rendered durations differ. Compare the cut settings before running the test.")
        manifest = {
            "experiment": experiment,
            "variable": "on-screen opening text",
            "hypothesis": args.hypothesis,
            "source": {"name": name, "sha256": file_hash(snapshot), "duration_seconds": duration},
            "headline_layer": layer,
            "headline_window_seconds": [start, end],
            "preview_second": preview_at,
            "variants": variants,
        }
        write_json(comparison / "experiment.json", manifest)
        return export_results(comparison, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="Finished base video")
    parser.add_argument("output", type=Path, help="New directory for this comparison")
    parser.add_argument("--experiment", required=True, help="Short lowercase experiment ID")
    parser.add_argument("--hook", required=True, action="append", nargs=2, metavar=("LABEL", "TEXT"))
    parser.add_argument("--hypothesis")
    parser.add_argument("--base-edit", type=Path, help="Optional effect edit with a headline layer")
    parser.add_argument("--headline-layer", type=int, help="Zero-based layer index in --base-edit")
    parser.add_argument("--preset", help="Effect preset when a base edit is omitted")
    parser.add_argument("--start", type=float, help="Start of the headline in seconds")
    parser.add_argument("--end", type=float, help="End of the headline in seconds")
    try:
        manifest = compare(parser.parse_args())
        print(json.dumps({"experiment_manifest": str(manifest)}, ensure_ascii=False, indent=2))
    except (VariantError, StudioError, OSError, ValueError, KeyError) as error:
        print(f"Reel variants: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
