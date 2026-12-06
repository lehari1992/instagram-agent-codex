"""Drawing surface for original LeHari Reel presets."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont, ImageOps

from reel_motion import depth_focus, motion_layer
from reel_reference_fonts import reference_font

PALETTES = {
    "lehari": {"bg": "#142338", "ink": "#FAF5EA", "accent": "#FF9B62", "muted": "#BDD0E8", "secondary": "#BFEA86"},
    "paper": {"bg": "#F5EDE0", "ink": "#202839", "accent": "#B34220", "muted": "#526379", "secondary": "#C2DEC6"},
    "after-dark": {"bg": "#211837", "ink": "#FBF4FF", "accent": "#D5ADF8", "muted": "#C6B4D8", "secondary": "#BDECCB"},
}
FONT_ROLES = {
    "display": "heading", "condensed": "heading", "heading": "heading", "geometric": "heading",
    "serif": "serif", "editorial": "serif", "italic": "italic", "editorial italic": "italic",
    "mono": "mono", "marker": "marker", "body": "body", "caption": "caption",
}


@dataclass(frozen=True)
class Preset:
    name: str
    category: str
    draw: object
    use: str
    needs: tuple = ()
    timing: str = ""
    caveat: str = ""
    track: bool = False
    matte: bool = False
    audio: bool = False


def clamp(value, low=0.0, high=1.0):
    return min(high, max(low, value))


def ease(value):
    p = clamp(value)
    return p * p * (3 - 2 * p)


def lerp(left, right, step):
    return left + (right - left) * step


@lru_cache(maxsize=128)
def font_for(size, family, weight):
    family = {"mono": "DejaVuSansMono", "serif": "DejaVuSerif"}.get(family, "DejaVuSans")
    suffix = "-Bold" if weight in {"bold", "black", "heavy", "semibold"} else ""
    name = f"{family}{suffix}.ttf"
    choices = (name, str(Path("/usr/share/fonts/truetype/dejavu") / name),
               "Arial Bold.ttf" if suffix else "Arial.ttf")
    for candidate in choices:
        try:
            return ImageFont.truetype(candidate, size=max(2, size))
        except OSError:
            continue
    return ImageFont.load_default(size=max(2, size))


def color(value):
    if value is None:
        return None
    if isinstance(value, str):
        return ImageColor.getcolor(value, "RGBA")
    return tuple(value)


def face_bounds(face, size):
    x, y, w, h = face
    width, height = size
    return ((x - w / 2) * width, (y - h / 2) * height,
            (x + w / 2) * width, (y + h / 2) * height)


def normalized_face(bounds, size):
    left, top, right, bottom = bounds
    width, height = size
    left, right = clamp(left, 0, width), clamp(right, 0, width)
    top, bottom = clamp(top, 0, height), clamp(bottom, 0, height)
    if left >= right or top >= bottom:
        return None
    return ((left + right) / (2 * width), (top + bottom) / (2 * height),
            (right - left) / width, (bottom - top) / height)


def project_face(face, box, input_size):
    if face is None:
        return None
    x, y, right, bottom = box
    left, top, end_x, end_y = face_bounds(face, input_size)
    return normalized_face((left - x, top - y, end_x - x, end_y - y), (right - x, bottom - y))


def composite_face(previous, current, box, size):
    """Combine the visible original areas and the remapped face inside a changed panel."""
    x, y, right, bottom = box
    visible = []
    if previous is not None:
        left, top, end_x, end_y = face_bounds(previous, size)
        pieces = [(left, top, min(end_x, x), end_y), (max(left, right), top, end_x, end_y),
                  (left, top, end_x, min(end_y, y)), (left, max(top, bottom), end_x, end_y)]
        visible.extend(part for part in pieces if part[0] < part[2] and part[1] < part[3])
    if current is not None:
        left, top, end_x, end_y = face_bounds(current, (right - x, bottom - y))
        visible.append((left + x, top + y, end_x + x, end_y + y))
    if not visible:
        return None
    return normalized_face((min(part[0] for part in visible), min(part[1] for part in visible),
                            max(part[2] for part in visible), max(part[3] for part in visible)), size)


def crop_box(size, scale, cx, cy):
    width, height = size
    scale = max(1, scale)
    w, h = max(1, width / scale), max(1, height / scale)
    left = clamp(cx * width - w / 2, 0, width - w)
    top = clamp(cy * height - h / 2, 0, height - h)
    x, y = round(left), round(top)
    return x, y, max(x + 1, round(left + w)), max(y + 1, round(top + h))


class Scene:
    def __init__(self, frame, *, p=0, seconds=0, duration=1, index=0, palette=None, title="", subtitle="",
                 labels=(), value=None, points=(), images=(), face=None, matte=None, waveform=(), pause_frame=None,
                 typography="classic", motion="off", depth=0, fps=30, fonts=None):
        self.source = frame.convert("RGB")
        self.frame = depth_focus(self.source, matte, depth, seconds, duration)
        self.width, self.height = frame.size
        self.p = clamp(p)
        self.seconds = seconds
        self.duration = duration
        self.index = index
        self.palette = palette or PALETTES["lehari"]
        self.bg, self.ink, self.accent, self.muted, self.secondary = (
            self.palette[key] for key in ("bg", "ink", "accent", "muted", "secondary")
        )
        self.title, self.subtitle, self.labels = title, subtitle, tuple(labels)
        self.value, self.points = value, tuple(points)
        self.images = list(images)
        self.face = face
        self.matte = matte
        self.waveform = tuple(waveform)
        self.pause_frame = pause_frame if pause_frame is not None else self.source
        self.typography = typography
        self.fonts = fonts or {}
        self.motion, self.fps = motion, fps
        self._front = None
        self._back = None
        self._reframes = []
        self.unit = min(self.width / 540, self.height / 480)

    def replace(self, image):
        self.frame = image.convert("RGB")
        if self.frame.size != (self.width, self.height):
            self.frame = self.frame.resize((self.width, self.height), Image.Resampling.LANCZOS)

    def canvas(self, back=False):
        target = "_back" if back else "_front"
        layer = getattr(self, target)
        if layer is None:
            layer = Image.new("RGBA", (self.width, self.height))
            setattr(self, target, layer)
        return layer

    def xy(self, x, y):
        return round(x * self.width), round(y * self.height)

    def rect(self, rect):
        return (*self.xy(*rect[:2]), *self.xy(*rect[2:]))

    def pixels(self, size, floor=0):
        return max(floor, round(size * self.unit))

    def box(self, rect, fill, radius=0, outline=None, width=2, back=False):
        coords = self.rect(rect)
        if coords[2] <= coords[0] or coords[3] <= coords[1]:
            return
        pen = ImageDraw.Draw(self.canvas(back))
        if radius:
            pen.rounded_rectangle(coords, radius=self.pixels(radius), fill=color(fill),
                                  outline=color(outline), width=self.pixels(width, 1))
        else:
            pen.rectangle(coords, fill=color(fill), outline=color(outline), width=self.pixels(width, 1))

    def ellipse(self, rect, fill, outline=None, width=2, back=False):
        coords = self.rect(rect)
        if coords[2] < coords[0] or coords[3] < coords[1]:
            return
        ImageDraw.Draw(self.canvas(back)).ellipse(coords, fill=color(fill), outline=color(outline),
                                                  width=self.pixels(width, 1))

    def line(self, points, fill, width=3, back=False):
        points = [self.xy(*pt) for pt in points]
        if len(points) >= 2:
            ImageDraw.Draw(self.canvas(back)).line(points, fill=color(fill),
                                                   width=self.pixels(width, 1), joint="curve")

    def typeface(self, size, family, weight, value, *, role=None):
        role = role or FONT_ROLES.get(family, "body")
        branded_family = self.fonts.get(role)
        if role == "italic":
            branded_family = branded_family or self.fonts.get("serif")
        if branded_family:
            style = f"{weight} italic" if role == "italic" else weight
            font = reference_font(branded_family, style, size, text=value)
            if font is not None:
                return font
        if self.typography == "reference":
            font = reference_font(family, weight, size, text=value)
            if font is not None:
                return font
        return font_for(size, family, weight)

    def text(self, value, x, y, size, fill=None, align="left", valign="middle", weight="bold",
             family="sans", max_width=None, back=False, stroke=0):
        text_value = str(value)
        if not text_value.strip() or size <= 0:
            return
        pixels = self.pixels(size, 1)
        spacing = self.pixels(5)
        role = FONT_ROLES.get(family, "heading" if size >= 38 else "body")
        font = self.typeface(pixels, family, weight, text_value, role=role)
        if max_width:
            peak = max(font.getlength(line) for line in text_value.split("\n"))
            max_px = max_width * self.width
            if peak > max_px:
                pixels = max(2, int(pixels * max_px / peak))
                font = self.typeface(pixels, family, weight, text_value, role=role)
        pen = ImageDraw.Draw(self.canvas(back))
        box = pen.multiline_textbbox((0, 0), text_value, font=font, spacing=spacing, align=align)
        px, py = self.xy(x, y)
        w, h = box[2] - box[0], box[3] - box[1]
        horizontal = {"left": 0, "center": .5, "right": 1}.get(align, 0)
        vertical = {"top": 0, "middle": .5, "center": .5, "bottom": 1}.get(valign, .5)
        pen.multiline_text((round(px - box[0] - w * horizontal), round(py - box[1] - h * vertical)),
                           text_value, font=font, fill=color(fill or self.ink), spacing=spacing, align=align,
                           stroke_width=self.pixels(stroke), stroke_fill=color(self.bg))

    def paste(self, image, rect, fit="cover", radius=0, opacity=1, back=False, angle=0, border=None):
        x, y, right, bottom = self.rect(rect)
        w, h = right - x, bottom - y
        if min(w, h) <= 0 or opacity <= 0 or x >= self.width or y >= self.height or right <= 0 or bottom <= 0:
            return
        if max(w, h) > 4 * max(self.width, self.height):
            return
        image = image.convert("RGBA")
        if fit == "contain":
            content = ImageOps.contain(image, (w, h), Image.Resampling.LANCZOS)
            result = Image.new("RGBA", (w, h))
            result.alpha_composite(content, ((w - content.width) // 2, (h - content.height) // 2))
        elif fit == "stretch":
            result = image.resize((w, h), Image.Resampling.LANCZOS)
        else:
            result = ImageOps.fit(image, (w, h), Image.Resampling.LANCZOS)
        r = self.pixels(radius)
        if r:
            mask = Image.new("L", (w, h))
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
            result.putalpha(ImageChops.multiply(result.getchannel("A"), mask))
        if border:
            ImageDraw.Draw(result).rounded_rectangle((0, 0, w - 1, h - 1), r, outline=color(border),
                                                     width=self.pixels(2, 1))
        if opacity < 1:
            result.putalpha(result.getchannel("A").point([round(i * opacity) for i in range(256)]))
        if angle:
            result = result.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
            x -= (result.width - w) // 2
            y -= (result.height - h) // 2
        self.canvas(back).alpha_composite(result, (x, y))

    def photo(self, index):
        return self.images[index % len(self.images)] if self.images else self.source

    def crop(self, scale, cx=.5, cy=.5, image=None):
        original = image if image is not None else self.frame
        return self._window(original, crop_box(original.size, scale, cx, cy))

    def _window(self, image, box):
        return image.crop(box).resize((self.width, self.height), Image.Resampling.BICUBIC)

    def reframe(self, scale, cx=.5, cy=.5, image=None):
        """Commit a crop in current-scene coordinates and keep tracking aligned to it."""
        original = image if image is not None else self.frame
        if original.size != self.frame.size:
            raise ValueError("A reframed image must use the current scene's coordinates.")
        box = crop_box(original.size, scale, cx, cy)
        if box == (0, 0, self.width, self.height):
            self.replace(original)
            return
        self.replace(self._window(original, box))
        self.face = project_face(self.face, box, original.size)
        if self.matte is not None:
            self.matte = self._window(self.matte, box)
        self._reframes.append(box)

    @property
    def reframed(self):
        return bool(self._reframes)

    def reframe_matte(self, matte):
        """Apply the same committed windows to a mask withheld from the current effect."""
        for box in self._reframes:
            matte = self._window(matte, box)
        return matte

    def finish(self):
        output = self.frame
        if self._back is not None:
            behind = motion_layer(self._back, self.motion, self.seconds, self.duration, self.fps)
            if self.matte is not None:
                safe = ImageOps.invert(self.matte)
            else:
                safe = Image.new("L", (self.width, self.height), 255)
                cx, cy, w, h = self.face or (.5, .53, .25, .30)
                ImageDraw.Draw(safe).ellipse(self.rect((cx - max(.26, w * 1.22), cy - max(.18, h * .87),
                                                       cx + max(.26, w * 1.22), 1.14)), fill=0)
            behind = behind.copy()
            behind.putalpha(ImageChops.multiply(behind.getchannel("A"), safe))
            output = Image.alpha_composite(output.convert("RGBA"), behind).convert("RGB")
        if self._front is not None:
            front = motion_layer(self._front, self.motion, self.seconds, self.duration, self.fps)
            output = Image.alpha_composite(output.convert("RGBA"), front).convert("RGB")
        return output
