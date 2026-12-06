"""Face-aware portrait finishing for talking-head Reels."""

from functools import lru_cache
from math import hypot

from PIL import Image, ImageChops, ImageDraw

from reel_preset_canvas import Preset, clamp, ease, lerp


GRADES = {
    "warm": [(3, 3), (0, 0), (-4, -2)],
    "neutral": [(0, 0), (0, 0), (0, 0)],
    "cool": [(-3, -3), (1, 0), (4, 2)],
}


@lru_cache(maxsize=3)
def grade_curve(palette):
    channels = []
    for shadows, lights in GRADES[palette]:
        table = []
        for value in range(256):
            level = value / 255
            contrast = (level - .5) * 1.07 + .5
            tone = (1 - level) * shadows + level * lights
            table.append(round(clamp(contrast * 255 + tone + 3, 0, 255)))
        channels.extend(table)
    return channels


@lru_cache(maxsize=8)
def finish_mask(size):
    width, height = 160, 240
    falloff = bytearray()
    for row in range(height):
        y = row / (height - 1)
        for col in range(width):
            x = col / (width - 1)
            edge = ease((hypot((x - .50) * 1.18, (y - .46) * .74) - .38) / .29)
            base = ease((y - .58) / .43)
            falloff.append(round(255 * max(.19 * edge, .63 * base)))
    return Image.frombytes("L", (width, height), bytes(falloff)).resize(size, Image.Resampling.BILINEAR)


@lru_cache(maxsize=8)
def dot_mask(size):
    width, height = size
    field = Image.new("L", size)
    draw = ImageDraw.Draw(field)
    spacing = max(5, round(width * .0135))
    radius = max(1, round(spacing * .12))
    for row, y in enumerate(range(spacing // 2, round(height * .74), spacing)):
        fade = ease((.74 - y / height) / .44)
        if not fade:
            continue
        for x in range(spacing // 2 if row % 2 == 0 else spacing, width, spacing):
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=round(42 * fade))
    return field


def cinematic_portrait(scene):
    tone = scene.labels[0].casefold() if scene.labels else "warm"
    grade = tone if tone in GRADES else "warm"
    texture = len(scene.labels) > 1 and scene.labels[1].casefold() == "texture"
    strength = min(ease(scene.p / .16), ease((1 - scene.p) / .18))
    if strength <= 0:
        return

    portrait = scene.frame.point(grade_curve(grade))
    midnight = Image.new("RGB", portrait.size, "#0C151A")
    if texture and scene.matte is not None:
        background = ImageChops.invert(scene.matte)
        pattern = ImageChops.multiply(dot_mask(portrait.size), background)
        portrait = Image.composite(midnight, portrait, pattern)
    portrait = Image.composite(midnight, portrait, finish_mask(portrait.size))
    portrait = Image.blend(scene.frame, portrait, .85 * strength)

    zoom_max = clamp(scene.value if scene.value is not None else 13, 0, 26) / 100
    emphasis = ease((scene.p - .17) / .28)
    release = ease((scene.p - .76) / .24)
    scale = 1 + zoom_max * emphasis * (1 - release)
    if scene.face:
        face_x, face_y, _, _ = scene.face
        x, y = lerp(.5, face_x, .22), lerp(.50, face_y, .35)
    else:
        x, y = .5, .46
    if scale > 1.001:
        scene.reframe(scale, x, y, image=portrait)
    else:
        scene.replace(portrait)


PRESETS = {
    "cinematic-portrait": Preset(
        "cinematic-portrait", "portrait", cinematic_portrait,
        "Focus attention with a restrained color finish, bottom fade, and eased face-aware punch-in.",
        timing="A shot or a 2–5 second spoken beat",
        caveat="Set value to the maximum punch-in percent. Use warm, neutral, or cool as the first label. "
               "Add texture as a second label for dots behind a tracked subject.",
        track=True, matte=True,
    ),
}
