"""Native material studies for LeHari's vertical video renderer."""

from functools import lru_cache
from math import cos, pi, sin, tau

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from reel_preset_canvas import Preset, clamp, color, ease, lerp


SILVER = (
    (0, "#647681"), (.13, "#DCE5EB"), (.25, "#F9F7F0"), (.34, "#718795"),
    (.46, "#192B40"), (.51, "#627481"), (.59, "#EEF8FF"), (.67, "#BBCEDC"),
    (.79, "#43516C"), (.89, "#151E35"), (1, "#BAC8D9"),
)


def mix(left, right, progress):
    return tuple(round(lerp(a, b, progress)) for a, b in zip(left, right))


def rgba(swatch, opacity):
    return (*color(swatch)[:3], round(255 * clamp(opacity)))


@lru_cache(maxsize=6)
def studio_plate(width, height, background, accent):
    """Make a room light falloff and a soft floor plane without texture assets."""
    size = (width, height)
    width, height = max(8, width // 4), max(8, height // 4)
    base = mix(color(background)[:3], (16, 16, 22), .71)
    highlight = mix(base, color(accent)[:3], .28)
    light = Image.new("L", (width, height))
    halo = ImageOps.invert(Image.radial_gradient("L")).resize((round(width * 1.5), round(height * .96)))
    light.paste(halo, (round(-width * .29), round(-height * .15)))
    picture = ImageOps.colorize(light, base, highlight).convert("RGBA")
    floor = Image.new("RGBA", picture.size)
    ImageDraw.Draw(floor).rectangle((0, height * .71, width, height), fill=(*base, 151))
    plate = Image.alpha_composite(picture, floor.filter(ImageFilter.GaussianBlur(max(2, height / 27))))
    return plate.convert("RGB").resize(size, Image.Resampling.BILINEAR)


def use_studio(scene):
    scene.replace(studio_plate(scene.width, scene.height, scene.bg, scene.accent))


@lru_cache(maxsize=1)
def torus():
    """Sample the vertices, surface normals, and quad topology of an original ring."""
    major, minor = 60, 26
    vertices, facets = [], []
    for row in range(major):
        u = tau * row / major
        radius = .31 + .041 * cos(3 * u)
        for column in range(minor):
            v = tau * column / minor
            ring = .85 + radius * cos(v)
            vertices.append((ring * cos(u), ring * sin(u), radius * sin(v)))
            um, vm = u + pi / major, v + pi / minor
            normal = (cos(um) * cos(vm), sin(um) * cos(vm), sin(vm))
            following_row, following_column = (row + 1) % major, (column + 1) % minor
            facets.append(((row * minor + column, following_row * minor + column,
                            following_row * minor + following_column, row * minor + following_column), normal))
    return vertices, facets


def render_ring(side, pitch, yaw, accent):
    """Project, light, cull, and paint the ring in camera depth order."""
    vertices, facets = torus()
    sx, cx, sy, cy = sin(pitch), cos(pitch), sin(yaw), cos(yaw)

    def rotate(point):
        x, y, z = point
        ry, rz = y * cx - z * sx, y * sx + z * cx
        return x * cy + rz * sy, ry, -x * sy + rz * cy

    points = [rotate(point) for point in vertices]
    lens = 3.9
    projected = [(round(side / 2 + side * .33 * lens * x / (lens - z)),
                  round(side / 2 - side * .33 * lens * y / (lens - z))) for x, y, z in points]
    material = mix(color(accent)[:3], (157, 172, 196), .32)
    cold, hot = (152, 204, 245), (255, 246, 230)
    drawn = []
    for indices, normal in facets:
        nx, ny, nz = rotate(normal)
        x, y, z = points[indices[0]]
        facing = (nz * (lens - z) - nx * x - ny * y) / lens
        if facing <= -.06:
            continue
        diffuse = clamp(-.54 * nx + .62 * ny + .57 * nz)
        panel = clamp(-.37 * nx + .45 * ny + .81 * nz) ** 14
        strip = clamp(.75 * nx + .08 * ny + .66 * nz) ** 25
        bounce = clamp(-.33 * ny + .13 * nx) * .37
        rim = (1 - clamp(facing)) ** 4 * .55
        shade = mix((28, 29, 44), material, .29 + .62 * diffuse + bounce)
        shade = mix(shade, cold, clamp(rim + .54 * strip))
        shade = mix(shade, hot, min(.97, panel * .90 + diffuse ** 5 * .13))
        drawn.append((sum(points[index][2] for index in indices), indices, (*shade, 255)))

    plate = Image.new("RGBA", (side, side))
    draw = ImageDraw.Draw(plate)
    for _, indices, shade in sorted(drawn):
        draw.polygon([projected[index] for index in indices], fill=shade)
    return plate


def emblem_bounds(scene, cx, cy, width, height):
    half_width, half_height = width / (2 * scene.width), height / (2 * scene.height)
    return cx - half_width, cy - half_height, cx + half_width, cy + half_height


def orbit_type(scene):
    opacity = ease(scene.seconds / .28)
    wide = scene.width > scene.height
    if scene.title:
        scene.line(((.09, .073), (.09 + .102 * opacity, .073)), rgba(scene.accent, opacity), 2)
        scene.text(scene.title, .089, .143, 59, rgba("#FAF4EC", opacity), family="condensed", max_width=.80)
    if scene.subtitle:
        scene.text(scene.subtitle, .091, .231 if wide else .207, 30, rgba("#DFC4B7", opacity),
                   family="italic", max_width=.79)


def orbit_object_3d(scene):
    use_studio(scene)
    orbit_type(scene)
    turns = clamp(scene.value if scene.value is not None else 1, .25, 3)
    phase = scene.p * tau * turns
    pitch, yaw = .42 + .30 * sin(phase * .83 + .2), -.61 + phase
    screen = min(scene.width * .81, scene.height * .61)
    # Oversample small canvases while bounding work for 4K source shots.
    side = max(96, min(640, round(screen * 1.3)))
    plate = render_ring(side, pitch, yaw, scene.accent)
    object_y = .475 - .014 * sin(phase)

    shadow = Image.new("RGBA", (256, 82))
    pen = ImageDraw.Draw(shadow)
    pen.ellipse((21, 22, 237, 60), fill=(0, 0, 0, 179))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    scene.paste(shadow, emblem_bounds(scene, .501, .72, screen * .84, screen * .20), fit="stretch")

    mirror = ImageOps.flip(plate).resize((side, max(12, round(side * .31))), Image.Resampling.BILINEAR)
    fade = Image.frombytes("L", (1, mirror.height), bytes(
        round(79 * (1 - y / max(1, mirror.height - 1)) ** 2) for y in range(mirror.height)
    )).resize(mirror.size)
    mirror.putalpha(ImageChops.multiply(mirror.getchannel("A"), fade))
    mirror = mirror.filter(ImageFilter.GaussianBlur(3.2))
    scene.paste(mirror, emblem_bounds(scene, .50, .765, screen * .86, screen * .27), fit="stretch")
    scene.paste(plate, emblem_bounds(scene, .50, object_y, screen, screen), fit="stretch")


def source_mark(scene):
    """Use actual transparency, or remove a flat background from a silhouette."""
    if scene.images:
        asset = fitted_mark(scene.images[0].convert("RGBA"), (600, 600))
        alpha = asset.getchannel("A")
        if alpha.getextrema() == (255, 255):
            gray = asset.convert("L")
            width, height = gray.size
            corners = sorted(gray.getpixel(point) for point in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)))
            backdrop = (corners[1] + corners[2]) // 2
            contrast = ImageChops.difference(gray, Image.new("L", gray.size, backdrop))
            high = contrast.getextrema()[1]
            if high > 45:
                alpha = contrast.point(lambda level: round(255 * clamp((level - 20) / max(1, high - 35))))
            else:
                alpha = None
        if alpha is not None and alpha.getbbox():
            return alpha.crop(alpha.getbbox())

    text = " ".join((scene.title or (scene.labels[0] if scene.labels else "LeHari")).split()) or "LeHari"
    regular = scene.typeface(160, "condensed", "black", text)
    left, top, right, bottom = regular.getbbox(text)
    alpha = Image.new("L", (max(2, right - left), max(2, bottom - top)))
    ImageDraw.Draw(alpha).text((-left, -top), text, font=regular, fill=255)
    return alpha


def fitted_mark(image, limit):
    scale = min(limit[0] / image.width, limit[1] / image.height)
    size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
    return image.resize(size, Image.Resampling.LANCZOS)


def flow_mask(alpha, size, phase, intensity):
    mask = Image.new("L", size)
    mark = fitted_mark(alpha, (size[0] - 46, size[1] - 47))
    mask.paste(mark, ((size[0] - mark.width) // 2, (size[1] - mark.height) // 2))
    if intensity <= .001:
        return mask

    width, height = size

    def deform(x, y):
        return (x + (4.3 * sin(y / height * 7 + phase) + 2.1 * sin(x / width * 5 - phase)) * intensity,
                y + (8.4 * sin(x / width * 6 - phase * 1.07) + 1.6 * sin(y / height * 6 + phase)) * intensity)

    mesh = []
    for row in range(10):
        top, bottom = round(row * height / 10), round((row + 1) * height / 10)
        for col in range(16):
            left, right = round(col * width / 16), round((col + 1) * width / 16)
            quad = (*deform(left, top), *deform(left, bottom), *deform(right, bottom), *deform(right, top))
            mesh.append(((left, top, right, bottom), quad))
    return mask.transform(size, Image.Transform.MESH, mesh, Image.Resampling.BILINEAR)


@lru_cache(maxsize=1)
def silver_ramp():
    stops = [(x, color(swatch)[:3]) for x, swatch in SILVER]
    strip = []
    for sample in range(256):
        t = sample / 255
        for (a, left), (b, right) in zip(stops, stops[1:]):
            if a <= t <= b:
                strip.append(mix(left, right, (t - a) / (b - a)))
                break
    return strip


def plate_chrome(mask, phase, accent):
    width, height = mask.size
    strip = silver_ramp()
    skew = .13 * cos(phase * .73)
    wave = .056 * sin(phase)
    bands = Image.new("RGB", (1, height + 96))
    bands.putdata([strip[round(255 * clamp((y - 48) / height + wave))] for y in range(height + 96)])
    metal = bands.resize((width, bands.height)).transform(
        mask.size, Image.Transform.AFFINE, (1, 0, 0, skew, 1, 48 - width * skew / 2), Image.Resampling.BILINEAR,
    )
    metal = Image.blend(metal, Image.new("RGB", mask.size, accent), .10)

    shine = Image.new("L", mask.size)
    center = width * (.22 + .56 * (.5 + .5 * sin(phase - .67)))
    ImageDraw.Draw(shine).polygon(((center - 30, 0), (center + 45, 0),
                                  (center - 38, height), (center - 97, height)), fill=154)
    shine = shine.filter(ImageFilter.GaussianBlur(20))
    metal = Image.composite(Image.new("RGB", mask.size, "#F4F9FC"), metal, shine)
    softened = mask.filter(ImageFilter.GaussianBlur(2.2))
    bright_edge = ImageChops.subtract(softened, ImageChops.offset(softened, 2, 3)).point(lambda v: min(225, 3 * v))
    dark_edge = ImageChops.subtract(softened, ImageChops.offset(softened, -2, -3)).point(lambda v: min(195, 2 * v))
    metal = Image.composite(Image.new("RGB", mask.size, "#101D30"), metal, dark_edge)
    metal = Image.composite(Image.new("RGB", mask.size, "#FFFDF6"), metal, bright_edge).convert("RGBA")
    metal.putalpha(mask)
    return metal


def chrome_logo(scene):
    use_studio(scene)
    alpha = ease(scene.seconds / min(.28, max(.07, scene.duration * .34)))
    if alpha <= 0:
        return
    phase = scene.p * tau
    distortion = clamp(scene.value if scene.value is not None else .55)
    side = (470, 294)
    mark = flow_mask(source_mark(scene), side, phase, distortion)
    chrome = plate_chrome(mark, phase, scene.accent)
    width = min(scene.width * .91, scene.height * (1.32 if scene.subtitle else 1.50)) * lerp(.91, 1, alpha)
    height = width * side[1] / side[0]
    y = .467 + .032 * (1 - alpha)
    box = emblem_bounds(scene, .5, y, width, height)
    glow = Image.new("RGBA", side, scene.accent)
    glow.putalpha(mark.filter(ImageFilter.GaussianBlur(19)).point(lambda v: round(v * .32)))
    scene.paste(glow, box, fit="stretch", opacity=alpha)
    scene.paste(chrome, box, fit="stretch", opacity=alpha)
    if scene.subtitle:
        scene.text(scene.subtitle, .50, .72 if scene.height >= scene.width else .87, 29,
                   rgba("#F1E8E2", alpha), align="center", family="italic", max_width=.80)


PRESETS = {
    "orbit-object-3d": Preset(
        "orbit-object-3d", "media", orbit_object_3d,
        "Stage an original dimensional object with a lit orbit, cast shadow, and soft floor reflection.",
        timing="1.8–4 s", caveat="Optional title and subtitle. Set value to between 0.25 and 3 revolutions.",
    ),
    "chrome-logo": Preset(
        "chrome-logo", "typography", chrome_logo,
        "Reveal a liquid chrome mark using a supplied logo silhouette or typed brand name.",
        timing="1.6–3.4 s", caveat="The first asset may be a transparent logo or a flat, high-contrast silhouette. "
        "Without one, the title or first label becomes the mark. Set value from 0 to 1 for stronger distortion.",
    ),
}
