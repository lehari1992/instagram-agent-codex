#!/usr/bin/env python3
"""Find bundled Reel effects, reusable local assets, and documented external tools."""

import argparse
import json
from pathlib import Path
import sys

from reel_presets import ALL_PRESETS, IMAGE_FORMATS, VIDEO_FORMATS
from reel_sfx import SFX_DEFAULT_DURATIONS

CATALOG = Path(__file__).resolve().parents[1] / "assets" / "asset-library.json"
KINDS = ("visual", "sound", "external", "project")
MEDIA = IMAGE_FORMATS | VIDEO_FORMATS | {".m4a", ".mp3", ".wav", ".flac", ".aac", ".ogg"}


def library_rows(project=None):
    for slug, preset in ALL_PRESETS.items():
        yield {"id": slug, "name": preset.name, "kind": "visual", "category": preset.category,
               "use": preset.use}
    for name, duration in SFX_DEFAULT_DURATIONS.items():
        yield {"id": name, "name": name.replace("-", " ").title(), "kind": "sound",
               "category": "sound effect", "duration": duration, "use": "Locally synthesized"}
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    for item in data["external"]:
        yield {**item, "kind": "external"}
    if project is not None:
        folder = project.expanduser().resolve(strict=True)
        if not folder.is_dir():
            raise ValueError("Choose a local folder containing your approved reusable assets.")
        for path in sorted(folder.rglob("*")):
            if path.suffix.lower() in MEDIA and path.is_file() and not path.is_symlink():
                relative = path.relative_to(folder)
                if not any(part.startswith(".") for part in relative.parts):
                    yield {"id": relative.as_posix(), "name": path.stem, "kind": "project",
                           "category": path.suffix.lower()[1:], "use": "Local project asset"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=KINDS, help="choose one part of the library")
    parser.add_argument("--query", help="find a term in names, descriptions, or capabilities")
    parser.add_argument("--assets", type=Path, help="list compatible media from an approved project folder")
    parser.add_argument("--json", action="store_true", help="print full entries as JSON")
    args = parser.parse_args()
    try:
        query = (args.query or "").strip().casefold()
        rows = [entry for entry in library_rows(args.assets) if
                (args.kind is None or entry["kind"] == args.kind) and
                (not query or query in " ".join(str(value) for value in entry.values()).casefold())]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            for item in rows:
                print(f"{item['kind']:8} {item['id']:28} {item['name']}")
            if not rows:
                print("No matching assets or tools.")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"IG Master asset library: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
