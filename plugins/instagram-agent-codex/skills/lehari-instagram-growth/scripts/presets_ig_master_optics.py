"""Local optical refraction and animated color fields for IG Master."""

from functools import lru_cache
from math import cos, exp, sin

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from reel_preset_canvas import Preset, clamp, color, ease


def envelope(scene, limit=.30):
    window = min(limit, scene.duration * .24)
    if window <= 0:
        return 0
    return ease(scene.seconds / window) * ease((scene.duration - scene.seconds) / window)


def warped(source, size, sample, steps=(12, 10)):
    """Sample each cell's four vertices from the live image with bicubic filtering."""
    width, height = size
    nx, ny = min(steps[0], width), min(steps[1], height)
    xs = [round(index * width / nx) for index in range(nx + 1)]
    ys = [round(index * height / ny) for index in range(ny + 1)]
    points = [[sample(x, y) for x in xs] for y in ys]
    mesh = []
    for row in range(ny):
        for column in range(nx):
            box = (xs[column], ys[row], xs[column + 1], ys[row + 1])
            quad = (*points[row][column], *points[row + 1][column],
                    *points[row + 1][column + 1], *points[row][column + 1])
            mesh.append((box, quad))
    return source.transform(size, Image.Transform.MESH, mesh, resample=Image.Resampling.BICUBIC)


def rgb(swatch):
    return color(swatch)[:3]


def rgba(swatch, opacity):
    return (*rgb(swatch), round(clamp(opacity) * 255))


def label_color(scene, image):
    patch = image.resize((1, 1), Image.Resampling.BOX).convert("L")
    level = patch.getpixel((0, 0))
    swatches = (scene.ink, scene.bg)

    def distance(swatch):
        swatch_level = Image.new("RGB", (1, 1), rgb(swatch)).convert("L").getpixel((0, 0))
        return abs(level - swatch_level)

    foreground = max(swatches, key=distance)
    return foreground if distance(foreground) >= 100 else ("#F9F7F2" if level < 128 else "#15151C")


def draw_labels(scene, rect, reference, alpha, heading_size):
    left, top, right, bottom = rect
    width, height = right - left, bottom - top
    fg = label_color(scene, reference)
    x = left + width * .10
    maximum = width * .80
    title_y = .45 if scene.title and scene.subtitle else .50
    if scene.title:
        scene.text(scene.title, x, top + height * title_y, heading_size, rgba(fg, alpha),
                   family="condensed", max_width=maximum)
    if scene.subtitle:
        y = .70 if scene.title else .50
        scene.text(scene.subtitle, x, top + height * y, min(26, heading_size * .55),
                   rgba(fg, alpha * .93), family="caption", weight="semibold", max_width=maximum)


def refract_glass(scene):
    alpha = envelope(scene)
    if not alpha:
        return
    strength = .66 if scene.value is None else clamp(scene.value)
    phase = scene.seconds * 1.64
    panel_width = .738 * (.96 + .04 * alpha)
    panel_height = min(.56, panel_width * .54 * scene.width / scene.height)
    cx = .50 + .017 * sin(phase + .35) + .016 * (1 - alpha)
    cy = .48 + .017 * cos(phase * .86)
    rect = (cx - panel_width / 2, cy - panel_height / 2, cx + panel_width / 2, cy + panel_height / 2)
    x0, y0, x1, y1 = scene.rect(rect)
    width, height = x1 - x0, y1 - y0
    if min(width, height) < 4:
        return

    def sample(x, y):
        u, v = 2 * x / width - 1, 2 * y / height - 1
        rim = max(abs(u), abs(v))
        bevel = exp(-((rim - .90) / .19) ** 2)
        bend = strength * (.046 + .109 * bevel)
        wave = strength * .034 * (1 - .50 * min(1, rim))
        dx = width * (u * bend + wave * sin(v * 4.3 + phase))
        dy = height * (v * bend + wave * cos(u * 3.4 - phase))
        return clamp(x0 + x - dx, 0, scene.width - 1), clamp(y0 + y - dy, 0, scene.height - 1)

    glass = warped(scene.frame, (width, height), sample, steps=(22, 18))
    blur = glass.filter(ImageFilter.GaussianBlur(scene.pixels(2 + 6 * strength, 1)))
    glass = Image.blend(glass, blur, .37 + .29 * strength)
    tint = Image.new("RGB", glass.size, rgb(scene.muted))
    glass = Image.blend(glass, tint, .17 + .08 * strength).convert("RGBA")
    radius = min(scene.pixels(39, 2), height // 3, width // 3)
    border = (0, 0, width - 1, height - 1)
    mask = Image.new("L", glass.size)
    ImageDraw.Draw(mask).rounded_rectangle(border, radius, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(.55))

    # Glancing light increases on the moving upper bevel and fades into the live image.
    highlight = Image.new("L", glass.size)
    sweep = width * (.46 + .29 * sin(phase * .76 - .7))
    ImageDraw.Draw(highlight).ellipse((sweep - .45 * width, -.44 * height,
                                       sweep + .45 * width, .43 * height), fill=152)
    highlight = highlight.filter(ImageFilter.GaussianBlur(scene.pixels(19, 2)))
    frosted = Image.new("RGBA", glass.size, rgb(scene.ink))
    frosted.putalpha(highlight)
    glass.alpha_composite(frosted)
    lip = Image.new("RGBA", glass.size)
    ImageDraw.Draw(lip).rounded_rectangle(border, radius, outline=rgba(scene.ink, .71),
                                         width=scene.pixels(1.15, 1))
    glass.alpha_composite(lip)
    if alpha < 1:
        mask = mask.point([round(value * alpha) for value in range(256)])
    glass.putalpha(mask)
    scene.canvas().alpha_composite(glass, (x0, y0))
    if scene.title or scene.subtitle:
        draw_labels(scene, rect, glass.convert("RGB"), alpha, min(68, .31 * height / scene.unit))


@lru_cache(maxsize=36)
def radial_field(width, height, strength):
    mask = ImageChops.invert(Image.radial_gradient("L"))
    mask = mask.point([round((value / 255) ** 2.15 * strength) for value in range(256)])
    return mask.resize((width, height), Image.Resampling.BICUBIC)


def wash(field, swatch, center, reach, opacity):
    width, height = field.size
    horizontal, vertical = (max(1, round(reach[0] * width)), max(1, round(reach[1] * height)))
    alpha = radial_field(horizontal, vertical, opacity)
    position = (round(center[0] * width - horizontal / 2), round(center[1] * height - vertical / 2))
    field.paste(rgb(swatch), (*position, position[0] + horizontal, position[1] + vertical), alpha)


def flow_gradient(scene):
    alpha = envelope(scene, .43)
    if not alpha:
        return
    level = .74 if scene.value is None else clamp(scene.value)
    phase = scene.seconds * 1.30
    scale = min(1, 224 / max(scene.width, scene.height))
    width, height = (max(1, round(scene.width * scale)), max(1, round(scene.height * scale)))
    field = Image.new("RGB", (width, height), rgb(scene.bg))
    wash(field, scene.muted, (.54 + .23 * cos(phase * .58), .19 + .22 * sin(phase * .72)), (1.41, 1.24), 185)
    wash(field, scene.secondary, (.19 + .27 * cos(phase * .56 + 1.2),
                                  .60 + .21 * sin(phase * .88 + .4)), (1.85, 1.10), 211)
    wash(field, scene.accent, (.75 + .23 * cos(phase * .73 + .9),
                               .53 + .25 * sin(phase * .64 - .5)), (1.67, 1.22), 229)

    def sample(x, y):
        u, v = x / width, y / height
        dx = sin(v * 5.1 + phase) + .32 * sin(u * 5.8 - phase * .82)
        dy = cos(u * 4.2 - phase * .64) * sin(v * 3.3 + phase * .9)
        return clamp(x + dx * width * .083, 0, width - 1), clamp(y + dy * height * .13, 0, height - 1)

    coiling = warped(field, field.size, sample, steps=(10, 10))
    gradient = coiling.resize(scene.frame.size, Image.Resampling.BICUBIC)
    scene.replace(Image.blend(scene.frame, gradient, level * alpha))
    if scene.title or scene.subtitle:
        text_area = (.08, .37, .88, .78)
        draw_labels(scene, text_area, scene.frame.crop(scene.rect(text_area)), alpha, 86)


PRESETS = {
    "refract-glass": Preset(
        "refract-glass", "optics", refract_glass,
        "Bend and soften live footage through a moving rounded glass lens.",
        timing="1.1–3 s", caveat="Value controls refraction strength from 0 to 1. Title and subtitle are optional.",
    ),
    "flow-gradient": Preset(
        "flow-gradient", "optics", flow_gradient,
        "Move smoothly blended brand colors through a fluid gradient over the shot.",
        timing="1.3–4 s", caveat="Value controls color blend from 0 to 1. Title and subtitle are optional.",
    ),
}
