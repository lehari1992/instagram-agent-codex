"""Licensed typography for LeHari reel effects and captions."""

from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING
import unicodedata

if TYPE_CHECKING:
    from PIL.ImageFont import FreeTypeFont


REFERENCE_FONTS_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"

_FAMILIES = {
    "sans": "inter",
    "body": "inter",
    "caption": "inter",
    "display": "archivo black",
    "condensed": "anton",
    "serif": "instrument serif",
    "italic": "instrument serif",
    "editorial": "playfair display",
    "editorial italic": "playfair display",
    "geometric": "montserrat",
    "mono": "space mono",
    "marker": "permanent marker",
}
_ITALIC_ROLES = {"italic", "editorial italic"}
_WEIGHTS = {
    "thin": 100,
    "extralight": 200,
    "ultralight": 200,
    "light": 300,
    "regular": 400,
    "normal": 400,
    "medium": 500,
    "semibold": 600,
    "demibold": 600,
    "bold": 700,
    "extrabold": 800,
    "ultrabold": 800,
    "black": 900,
    "heavy": 900,
}
_FACES = {
    "anton": ("Anton-Regular.ttf", None),
    "archivo black": ("ArchivoBlack-Regular.ttf", None),
    "instrument serif": ("InstrumentSerif-Regular.ttf", "InstrumentSerif-Italic.ttf"),
    "inter": ("Inter[opsz,wght].ttf", "Inter-Italic[opsz,wght].ttf"),
    "montserrat": ("Montserrat[wght].ttf", "Montserrat-Italic[wght].ttf"),
    "playfair display": ("PlayfairDisplay[wght].ttf", "PlayfairDisplay-Italic[wght].ttf"),
    "permanent marker": ("PermanentMarker-Regular.ttf", None),
}
_VARIABLE_FAMILIES = {"inter", "montserrat", "playfair display"}
_MONO_STYLES = {
    (False, False): "Regular",
    (False, True): "Italic",
    (True, False): "Bold",
    (True, True): "BoldItalic",
}


def _selection(family: str, weight: str | int) -> tuple[str, bool, int]:
    role = " ".join(family.casefold().replace("-", " ").replace("_", " ").split())
    name = _FAMILIES.get(role, role)
    style = str(weight).casefold().replace("-", "").replace("_", "").replace(" ", "")
    italic = role in _ITALIC_ROLES or "italic" in style or "oblique" in style
    style = style.replace("italic", "").replace("oblique", "")
    value = int(style) if style.isascii() and style.isdigit() else _WEIGHTS.get(style, 400)
    return name, italic, value


def _face_path(name: str, italic: bool, value: int) -> Path | None:
    if name == "space mono":
        style = _MONO_STYLES[value >= 600, italic]
        file = f"SpaceMono-{style}.ttf"
    else:
        if name not in _FACES:
            return None
        upright, slant = _FACES[name]
        file = slant if italic and slant else upright
    path = REFERENCE_FONTS_DIR / file
    return path if path.is_file() else None


def reference_font_path(family: str, weight: str | int = "regular") -> Path | None:
    """Return the bundled face path when the requested family is available."""
    return _face_path(*_selection(family, weight))


@lru_cache(maxsize=128)
def _load_face(name: str, italic: bool, value: int, size: int) -> "FreeTypeFont | None":
    path = _face_path(name, italic, value)
    if path is None:
        return None
    try:
        from PIL import ImageFont

        font = ImageFont.truetype(str(path), size)
    except (ImportError, OSError):
        return None
    if name in _VARIABLE_FAMILIES:
        try:
            axes = font.get_variation_axes()
            values = []
            for axis in axes:
                position = value if axis["name"] == b"Weight" else size
                values.append(max(axis["minimum"], min(position, axis["maximum"])))
            font.set_variation_by_axes(values)
        except (AttributeError, OSError):
            pass
    return font


@lru_cache(maxsize=2048)
def _has_character(name: str, italic: bool, character: str) -> bool:
    font = _load_face(name, italic, 400, 32)
    if font is None:
        return False
    missing = font.getmask("\uffff")
    glyph = font.getmask(character)
    return glyph.size != missing.size or bytes(glyph) != bytes(missing)


def reference_font(
    family: str, weight: str | int, size: int, *, text: str = ""
) -> "FreeTypeFont | None":
    """Load a reference face, using Inter for text the display face cannot draw."""
    name, italic, value = _selection(family, weight)
    if text and name != "inter":
        characters = set(unicodedata.normalize("NFC", text))
        if any(
            unicodedata.category(character)[0] in "LMN"
            and not _has_character(name, italic, character)
            for character in characters
        ):
            font = _load_face("inter", italic, value, size)
            if font is not None:
                return font
    return _load_face(name, italic, value, size)
