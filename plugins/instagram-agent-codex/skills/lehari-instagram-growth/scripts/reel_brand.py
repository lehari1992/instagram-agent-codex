#!/usr/bin/env python3
"""Load and validate a reusable brand profile for local Reel edits."""

from argparse import ArgumentParser
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import re
import sys

from reel_reference_fonts import reference_font_path
from reel_studio import StudioError


DEFAULT_BRAND_PATH = Path("instagram-workspace/brand.json")
INTENSITIES = ("minimal", "balanced", "bold")
COLOR_KEYS = ("bg", "ink", "accent", "muted", "secondary")
FONT_KEYS = ("heading", "body", "serif", "italic", "mono", "marker", "caption")
_TEXT_FIELDS = ("name", "niche", "voice", "language")
_PROFILE_FIELDS = {"colors", "fonts", "intensity", *_TEXT_FIELDS}
_HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}")


@dataclass(frozen=True)
class Brand:
    name: str | None = None
    niche: str | None = None
    voice: str | None = None
    language: str | None = None
    colors: dict[str, str] = field(default_factory=dict)
    fonts: dict[str, str] = field(default_factory=dict)
    intensity: str = "balanced"


def _options(data: dict, field_name: str, keys: tuple[str, ...]) -> dict:
    values = data.get(field_name, {})
    if not isinstance(values, dict):
        raise StudioError(f"Brand {field_name} must be a JSON object.")
    unknown = sorted(values.keys() - set(keys))
    if unknown:
        raise StudioError(
            f"Unknown brand {field_name} key {unknown[0]!r}. Use {', '.join(keys)}."
        )
    return values


def _colors(data: dict) -> dict[str, str]:
    colors = {}
    for key, value in _options(data, "colors", COLOR_KEYS).items():
        if not isinstance(value, str) or not _HEX_COLOR.fullmatch(value):
            raise StudioError(f"Brand color {key!r} must use the format #RRGGBB.")
        colors[key] = value.upper()
    return colors


def _fonts(data: dict) -> dict[str, str]:
    fonts = {}
    for key, value in _options(data, "fonts", FONT_KEYS).items():
        if not isinstance(value, str):
            raise StudioError(f"Choose a bundled font family or role for brand font {key!r}.")
        family = " ".join(value.casefold().replace("-", " ").replace("_", " ").split())
        if reference_font_path(family) is None:
            raise StudioError(
                f"Brand font {key!r} is not a bundled family or role. Try Inter, "
                "Instrument Serif, or Space Mono."
            )
        fonts[key] = family
    return fonts


def _optional_text(data: dict, key: str) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise StudioError(f"Brand {key} must be text.")
    return value.strip() or None


def load_brand(path: str | Path) -> Brand:
    """Load optional preferences from a local JSON profile."""
    path = Path(path).expanduser()
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise StudioError(f"Brand profile {path} was not found.") from error
    except json.JSONDecodeError as error:
        raise StudioError(f"Fix the brand profile JSON near line {error.lineno}.") from error
    except (OSError, UnicodeError) as error:
        raise StudioError(f"Could not read brand profile {path} as UTF-8.") from error
    if not isinstance(data, dict):
        raise StudioError("The brand profile must be a JSON object.")
    unknown = sorted(data.keys() - _PROFILE_FIELDS)
    if unknown:
        raise StudioError(f"Unknown brand profile field {unknown[0]!r}.")

    intensity = data.get("intensity", "balanced")
    if isinstance(intensity, str):
        intensity = intensity.strip().casefold()
    if intensity not in INTENSITIES:
        raise StudioError(f"Brand intensity must be {', '.join(INTENSITIES)}.")
    return Brand(
        **{key: _optional_text(data, key) for key in _TEXT_FIELDS},
        colors=_colors(data),
        fonts=_fonts(data),
        intensity=intensity,
    )


def main() -> int:
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("show", help="Validate and print a local brand profile.")
    show.add_argument("profile", nargs="?", type=Path, default=DEFAULT_BRAND_PATH)
    args = parser.parse_args()
    try:
        print(json.dumps(asdict(load_brand(args.profile)), ensure_ascii=False, indent=2))
    except StudioError as error:
        print(f"LeHari brand: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
