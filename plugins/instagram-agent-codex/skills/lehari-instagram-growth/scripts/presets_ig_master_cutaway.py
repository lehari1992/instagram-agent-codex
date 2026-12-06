"""Warm illustrative B-roll with mounted media, parallax, and a drawn connection."""

from functools import lru_cache
from math import sin

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from reel_preset_canvas import Preset, clamp, color, ease, lerp


PAPER = "#FAEED9"
PEACH = "#FFD2A1"


def tint(swatch, opacity):
    return (*color(swatch)[:3], round(255 * clamp(opacity)))


@lru_cache(maxsize=8)
def room(width, height):
    """Create an unfocused warm studio from window light and a desk plane."""
    size = (width, height)
    glow = ImageOps.invert(Image.radial_gradient("L")).resize((round(width * 1.48), round(height * 1.23)))
    light = Image.new("L", size)
    light.paste(glow, (round(width * .015), round(-height * .22)))
    base = ImageOps.colorize(light, "#2C2021", "#A87C65").convert("RGBA")
    planes = Image.new("RGBA", size)
    pen = ImageDraw.Draw(planes)
    pen.polygon([(0, .80 * height), (width, .75 * height), (width, height), (0, height)], fill="#644239")
    pen.polygon([(.67 * width, 0), (.93 * width, 0), (width, .22 * height), (width, .60 * height)],
                fill=(255, 219, 169, 52))
    pen.polygon([(.55 * width, 0), (.60 * width, 0), (width, .67 * height), (.96 * width, .70 * height)],
                fill=(44, 29, 29, 96))
    for x, y, radius, alpha in ((.90, .23, .033, 120), (.74, .32, .019, 92), (.14, .61, .045, 74),
                                (.82, .70, .053, 64), (.93, .70, .021, 110)):
        cx, cy, r = x * width, y * height, radius * min(size)
        pen.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 193, 132, alpha))
    base = Image.alpha_composite(base, planes.filter(ImageFilter.GaussianBlur(max(2, min(size) / 40))))
    return base.convert("RGB")


def background(scene):
    small = (max(8, scene.width // 3), max(8, scene.height // 3))
    if len(scene.images) > 2:
        supplied = ImageOps.fit(scene.images[2].convert("RGB"), small, Image.Resampling.LANCZOS)
        supplied = supplied.filter(ImageFilter.GaussianBlur(max(2, min(small) / 26)))
        base = Image.blend(supplied, room(*small), .46)
    else:
        base = room(*small)
    drift = ease(scene.p)
    scene.replace(scene.crop(1.12 + .019 * drift, .469 + .045 * drift, .49 - .014 * drift, image=base))


@lru_cache(maxsize=20)
def paper_art(accent, support):
    """Original graphic inserts used when no foreground assets were provided."""
    art = Image.new("RGB", (528, 352), "#EAD4BC" if support else "#233E3A")
    pen = ImageDraw.Draw(art)
    if support:
        pen.rounded_rectangle((172, 52, 369, 294), radius=67, fill="#C38266")
        pen.ellipse((221, 89, 322, 187), fill="#F8DDAC")
        pen.arc((190, 102, 354, 258), 31, 311, fill="#6C4945", width=11)
        pen.line(((91, 261), (158, 261), (202, 221)), fill="#745C50", width=3, joint="curve")
        pen.ellipse((83, 253, 99, 269), fill="#745C50")
    else:
        pen.rectangle((32, 30, 495, 321), outline="#759B86", width=2)
        pen.line((54, 268, 474, 268), fill="#789982", width=2)
        pen.ellipse((183, 63, 365, 245), fill="#597E6C")
        pen.ellipse((217, 97, 331, 211), fill="#EDB275")
        pen.arc((132, 90, 417, 242), 16, 343, fill="#F5D39E", width=5)
        pen.ellipse((403, 146, 428, 171), fill=accent)
        pen.line((54, 290, 122, 290), fill="#A8BD9E", width=6)
        pen.line((54, 303, 101, 303), fill="#648679", width=4)
    return art.convert("RGBA")


def mount(scene, index, reveal):
    x, y = 540, 402
    result = Image.new("RGBA", (x, y))
    shadow = Image.new("RGBA", result.size)
    ImageDraw.Draw(shadow).rounded_rectangle((22, 23, 526, 383), radius=22, fill=(25, 15, 14, 183))
    result.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)))
    pen = ImageDraw.Draw(result)
    pen.rounded_rectangle((14, 11, 519, 369), radius=24, fill=PAPER, outline="#FFF5E7", width=3)
    pen.rounded_rectangle((30, 27, 503, 335), radius=9, fill="#342926" if index == 0 else "#B9957C")
    artwork = scene.images[index] if index < len(scene.images) else paper_art(scene.accent, index == 1)
    artwork = ImageOps.contain(artwork.convert("RGBA"), (473, 308), Image.Resampling.LANCZOS)
    result.alpha_composite(artwork, (30 + (473 - artwork.width) // 2, 27 + (308 - artwork.height) // 2))
    pen.rounded_rectangle((32, 347, 97 if index == 0 else 74, 351), radius=2, fill="#A66A56")
    pen.rounded_rectangle((105, 347, 128, 351), radius=2, fill="#DDC2AA")
    blur = 5.2 * (1 - reveal) ** 2
    return result.filter(ImageFilter.GaussianBlur(blur)) if blur > .5 else result


def bounds(scene, x, y, width):
    height = width * scene.width / scene.height * (402 / 540)
    return (x - width / 2, y - height / 2, x + width / 2, y + height / 2)


def bezier(points, progress):
    u = 1 - progress
    weights = (u ** 3, 3 * u ** 2 * progress, 3 * u * progress ** 2, progress ** 3)
    return tuple(sum(point[axis] * weight for point, weight in zip(points, weights)) for axis in (0, 1))


def connector(scene, curve, progress):
    for step in range(1, 20):
        position = step / 20
        visibility = ease((progress - position) / .11)
        if visibility <= 0:
            break
        x, y = bezier(curve, position)
        radius = (.0036 + .0021 * visibility) * min(1, scene.height / scene.width)
        vertical = radius * scene.width / scene.height
        scene.ellipse((x - radius, y - vertical, x + radius, y + vertical), tint(PEACH, .91 * visibility))


def story_cutaway(scene):
    background(scene)
    # Timing stays in seconds for ordinary edits and scales down for short inserts.
    seconds = scene.seconds / clamp(scene.duration / 1.75, .1, 1)
    title = ease(seconds / .25)
    subtitle = ease((seconds - .19) / .39)
    hero = ease((seconds - .08) / .53)
    supporting = ease((seconds - .75) / .58)
    path = ease((seconds - .43) / .75)
    wide = scene.width > scene.height
    ratio = scene.height / scene.width
    w1 = min(.58, .49 * ratio)
    w2 = min(.42, .37 * ratio)
    sway = sin(scene.p * 2.8)
    x1, y1 = ((.31, .59) if wide else (.405, .426))
    x2, y2 = ((.729, .66) if wide else (.685, .685))
    y1 += .007 * sway
    y2 -= .009 * sway

    if scene.title or scene.subtitle:
        highlight_y = (.065 if wide else .078) + .015 * (1 - title)
        title_y = .142 if wide else .127
        subtitle_y = .238 if wide else .196
        scene.line(((.09, highlight_y), (.09 + .115 * title, highlight_y)), tint(PEACH, title), 2)
        scene.text(scene.title, .088, title_y + .022 * (1 - title), 64 if wide else 71,
                   tint(PAPER, title), family="condensed", weight="black", max_width=.80)
        scene.text(scene.subtitle, .091, subtitle_y + .025 * (1 - subtitle), 32,
                   tint(PEACH, subtitle), family="italic", weight="regular", max_width=.79)

    if path > 0:
        start = (x1 + .44 * w1, y1 - .029)
        end = (x2 + .18 * w2, y2 - .06) if not wide else (x2 - .44 * w2, y2 - .03)
        bend = end[0] + (.18 if not wide else .16)
        connector(scene, (start, (bend, start[1] - .08), (bend, end[1] - .032), end), path)
    if hero > 0:
        hero_width = w1 * lerp(.92, 1, hero)
        scene.paste(mount(scene, 0, hero), bounds(scene, x1 - .15 * (1 - hero), y1 + .055 * (1 - hero), hero_width),
                    fit="contain", opacity=hero, angle=6 + 8 * (1 - hero) - .74 * sway)
    if supporting > 0:
        support_width = w2 * lerp(.92, 1, supporting)
        scene.paste(mount(scene, 1, supporting), bounds(scene, x2 + .19 * (1 - supporting), y2 + .06 * (1 - supporting), support_width),
                    fit="contain", opacity=supporting, angle=-8 - 9 * (1 - supporting) + 1.06 * sway)


PRESETS = {
    "story-cutaway": Preset(
        "story-cutaway", "media", story_cutaway, "Replace the shot with a warm two-part illustrative cutaway.",
        timing="1.8–3.2 s", caveat="Optional assets are hero, support, and background in that order. Omit any trailing assets for original graphics.",
    ),
}
