"""Original LeHari edits for messages, typography, comparison and motion."""

import math
import random
from functools import lru_cache

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont

from reel_preset_canvas import Preset, clamp, ease, lerp


def _shade(color, opacity):
    rgb = ImageColor.getrgb(color)
    return (*rgb[:3], round(clamp(opacity) * 255))


def _phase(progress, begin, duration):
    return clamp((progress - begin) / duration)


def _spring(t):
    t = clamp(t)
    if t in (0, 1):
        return t
    return 1 - math.exp(-6.4 * t) * math.cos(8.8 * t)


def _value(scene):
    if scene.value is None:
        return scene.title.strip() or "Figure"
    return f"{scene.value:,.2f}".rstrip("0").rstrip(".")


def _card(scene, rect, image, angle=0, behind=False):
    x0, y0, x1, y1 = rect
    scene.paste(image, rect, fit="cover", radius=9, angle=angle, back=behind, border=scene.ink)
    if angle == 0:
        scene.line([(x0 + .013, y1 - .016), (x1 - .013, y1 - .016)], scene.accent, width=2, back=behind)


def _plot_points(scene, values, rect, progress):
    if len(values) < 2:
        return
    plot = values[:24]
    low, high = min(plot), max(plot)
    x0, y0, x1, y1 = rect
    points = [
        (lerp(x0, x1, i / (len(plot) - 1)), lerp(y1, y0, (item - low) / (high - low) if high != low else .5))
        for i, item in enumerate(plot)
    ]
    reach = (len(points) - 1) * clamp(progress)
    complete = min(len(points) - 2, math.floor(reach))
    left, right = points[complete], points[complete + 1]
    fraction = reach - complete
    tip = tuple(lerp(a, b, fraction) for a, b in zip(left, right))
    scene.line([*points[:complete + 1], tip], scene.accent, width=4)
    x, y = tip
    scene.ellipse((x - .009, y - .006, x + .009, y + .006), scene.accent)


def shoulder_comparison(s):
    right = s.p < .5
    local = s.p * 2 if right else (s.p - .5) * 2
    pan = ease(_phase(s.p, .35, .30))
    face_x, face_y = s.face[:2] if s.face else (.5, .47)
    side = lerp(-1, 1, pan)
    zoom = 1 + .17 * ease(_phase(s.p, 0, .22)) + .025 * math.sin(math.pi * pan)
    s.replace(s.crop(zoom, clamp(face_x + side * .085, .26, .74), face_y))
    enter = ease(_phase(local, .05, .32))
    start, end = (.55, .95) if right else (.05, .45)
    shift = (1 - enter) * (.12 if right else -.12)
    x0, x1, y0, y1 = start + shift, end + shift, .19, .39
    s.box((x0, y0, x1, y1), _shade(s.bg, .90 * enter), 10, outline=_shade(s.ink, .30 * enter))
    s.line([(x0 + .025, y0 + .032), (x0 + .071, y0 + .032)], _shade(s.accent, enter), width=3)
    title = s.labels[0 if right else 1] if len(s.labels) >= 2 else ("Before" if right else "After")
    s.text(title, x0 + .029, y0 + .062, 22, _shade(s.ink, enter), max_width=.33)
    if len(s.points) >= 4:
        midpoint = len(s.points) // 2
        values = s.points[:midpoint] if right else s.points[midpoint:]
    else:
        values = s.points
    if len(values) >= 2:
        _plot_points(s, values, (x0 + .039, y0 + .095, x1 - .039, y1 - .027), enter)
    elif s.subtitle:
        s.text(s.subtitle, x0 + .029, y0 + .113, 17, _shade(s.muted, enter), max_width=.33)


def message_ribbons(s):
    labels = s.labels[:4] or tuple(value for value in (s.title, s.subtitle) if value) or ("First note", "Next note")
    face_bottom = s.face[1] + s.face[3] * .6 if s.face else .50
    top = clamp(face_bottom + .035, .43, .545)
    for i, label in enumerate(labels):
        t = _phase(s.p, .05 + i * .153, .26)
        if t <= 0:
            continue
        settle = ease(t)
        x = .10 + (.04 if i % 2 else 0) + (1 - settle) * (.19 if i % 2 else -.20)
        y = top + .087 * i + (1 - settle) * .026
        s.box((x, y, x + .76, y + .075), _shade(s.bg, settle * .91), radius=14,
              outline=_shade(s.muted, settle * .30))
        s.ellipse((x + .027, y + .021, x + .080, y + .056), _shade(s.secondary, settle * .95))
        s.line([(x + .039, y + .039), (x + .068, y + .039)], _shade(s.bg, settle), width=2)
        s.text(label, x + .111, y + .039, 25, _shade(s.ink, settle), max_width=.59)


def center_grid(s):
    form = ease(_phase(s.p, 0, .38))
    background = Image.new("RGB", (s.width, s.height), s.bg)
    s.replace(Image.blend(s.frame, background, form * .94))
    x_origin, y_origin, width, height, gap_x, gap_y = .075, .235, .267, .155, .024, .022
    center = (x_origin + width + gap_x, y_origin + height + gap_y)
    final_rect = (*center, center[0] + width, center[1] + height)
    s.paste(s.source, tuple(lerp(a, b, form) for a, b in zip((0, 0, 1, 1), final_rect)), radius=10)
    for order, index in enumerate((1, 5, 7, 3, 0, 2, 8, 6)):
        reveal = ease(_phase(s.p, .22 + order * .055, .17))
        if reveal <= 0:
            continue
        row, column = divmod(index, 3)
        x, y = x_origin + column * (width + gap_x), y_origin + row * (height + gap_y)
        shift_x = (.5 - (x + width / 2)) * .14 * (1 - reveal)
        shift_y = (.5 - (y + height / 2)) * .14 * (1 - reveal)
        rect = (x + shift_x, y + shift_y, x + width + shift_x, y + height + shift_y)
        if s.images:
            s.paste(s.photo(order), rect, radius=8, opacity=reveal)
        else:
            s.box(rect, _shade(s.secondary, reveal * .26), radius=8, outline=_shade(s.ink, reveal * .28))
            s.line([(x + .054, y + .078), (x + width - .055, y + .078)], _shade(s.accent, reveal * .75), 2)
        if order < len(s.labels):
            s.box((x + .01, y + height - .045, x + width - .01, y + height - .01), _shade(s.bg, .85 * reveal), 4)
            s.text(s.labels[order], x + width / 2, y + height - .027, 13, _shade(s.ink, reveal),
                   align="center", max_width=width - .05)
    if s.title:
        s.text(s.title, .50, .145, 28, _shade(s.ink, form), align="center", max_width=.78)


@lru_cache(maxsize=1)
def _tape_art():
    tape = Image.new("RGBA", (492, 100))
    draw = ImageDraw.Draw(tape)
    draw.polygon([(0, 13), (482, 3), (472, 25), (491, 28), (479, 49), (492, 90), (5, 99),
                  (14, 78), (1, 58), (17, 43)], fill="#F1D26D")
    for i in range(19):
        x = (i * 27 + 11) % 487
        draw.line((x, 11, x + 16, 89), fill=(255, 247, 169, 55), width=1)
    return tape


def label_tape(s):
    enter = _spring(_phase(s.p, .03, .42))
    if enter <= 0:
        return
    cx = lerp(-.4, .48, enter)
    face_y = s.face[1] if s.face else .44
    y = clamp(face_y + .21, .48, .75)
    width = .77
    s.paste(_tape_art(), (cx - width / 2, y - .054, cx + width / 2, y + .054),
            fit="contain", angle=-7 * (1 - enter), opacity=clamp(enter))
    s.text(s.title or "Field note", cx, y, 32, "#29252B", align="center", max_width=.68)


def scale_marker(s):
    t = ease(_phase(s.p, .16, .53))
    x = .49
    face_bottom = s.face[1] + s.face[3] * .6 if s.face else .49
    y = clamp(face_bottom + .153, .625, .71)
    width, height = lerp(.27, .75, t), lerp(.11, .20, t)
    x0, x1, y0, y1 = x - width / 2, x + width / 2, y - height / 2, y + height / 2
    s.box((x0, y0, x1, y1), _shade(s.bg, .87), radius=4, outline="#9EDAF3", width=2)
    for xx, yy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1), (x, y0), (x, y1)):
        s.box((xx - .010, yy - .006, xx + .010, yy + .006), "#9EDAF3", radius=0)
    s.text(_value(s), x, y - .003, round(lerp(27, 78, t)), align="center", family="mono", max_width=width - .07)
    tip_x, tip_y = x1 + .022, y1 + .019
    s.line([(tip_x, tip_y), (tip_x - .052, tip_y - .036), (tip_x - .043, tip_y + .009)], "#D4FF87", width=4)
    if s.subtitle:
        reveal = ease(_phase(s.p, .49, .29))
        s.text(s.subtitle, x, y1 + .044, 18, _shade(s.muted, reveal), align="center", max_width=.74)


def waveform_cleanup(s):
    s.box((.071, .510, .929, .845), _shade(s.bg, .93), 18, outline=_shade(s.muted, .43))
    s.text(s.title or "Waveform edit", .120, .557, 25, max_width=.76)
    if not s.waveform:
        s.text("Add speech to see its waveform", .120, .660, 19, s.muted, max_width=.73)
        s.line([(.121, .724), (.873, .724)], s.secondary, 3)
        return
    step = max(1, math.ceil(len(s.waveform) / 64))
    bars = [max(s.waveform[n:n + step]) for n in range(0, len(s.waveform), step)]
    quiet_limit = max(.035, sum(bars) / len(bars) * .34)
    progress = ease(_phase(s.p, .12, .75))
    s.line([(.116, .651), (.883, .651)], s.muted, 1)
    s.line([(.116, .752), (.883, .752)], s.muted, 1)
    cleaned = [amplitude for amplitude in bars if amplitude > quiet_limit]
    for i, amplitude in enumerate(bars):
        x = lerp(.120, .88, i / max(1, len(bars) - 1))
        h = .004 + min(amplitude, 1) * .035
        passed = i / len(bars) <= progress
        color = s.accent if passed and amplitude > quiet_limit else _shade(s.muted, .50)
        s.line([(x, .651 - h), (x, .651 + h)], color, 3)
    for j, amplitude in enumerate(cleaned[:round(len(cleaned) * progress)]):
        x = lerp(.120, .88, j / max(1, len(cleaned) - 1))
        h = .005 + min(amplitude, 1) * .034
        s.line([(x, .752 - h), (x, .752 + h)], s.secondary, 4)
    s.text(s.subtitle or "Silence marks", .120, .801, 15, s.muted, max_width=.72)


def strike_type(s):
    entry = ease(_phase(s.p, 0, .32))
    y = lerp(.45, .36, entry)
    s.text(s.title or "ASSUMPTION", .50, y, round(lerp(54, 114, entry)), _shade(s.ink, .97 * entry),
           align="center", family="serif", max_width=.92, back=True)
    slash = ease(_phase(s.p, .36, .42))
    if slash > 0:
        s.line([(.078, y + .085), (lerp(.078, .92, slash), lerp(y + .085, y - .075, slash))],
               "#EC5F56", width=12, back=True)
        s.line([(.109, y + .090), (lerp(.109, .91, slash), lerp(y + .090, y - .064, slash))],
               _shade("#FDE3BD", .54), width=2, back=True)
    if s.subtitle and s.p >= .64:
        s.text(s.subtitle, .50, .65, 27, align="center", max_width=.80)


@lru_cache(maxsize=112)
def _font(font_size, italic=False):
    name = "DejaVuSerif-BoldItalic.ttf" if italic else "DejaVuSans-Bold.ttf"
    try:
        return ImageFont.truetype(name, font_size)
    except OSError:
        return ImageFont.load_default(size=font_size)


def _raster_type(caption, width, height, *, italic=False):
    caption = " ".join(caption.split())
    size = max(6, int(height * .68))
    typography = _font(size, italic=italic)
    while typography.getlength(caption) > width * .90 and size > 7:
        size -= max(1, size // 13)
        typography = _font(size, italic=italic)
    mask = Image.new("L", (width, height))
    ImageDraw.Draw(mask).text((width / 2, height / 2), caption, fill=255, font=typography, anchor="mm")
    return mask


@lru_cache(maxsize=152)
def _chalk_layers(caption):
    width, height = 544, 184
    base = _raster_type(caption, width, height, italic=True)
    grain = Image.new("L", (width, height))
    draw = ImageDraw.Draw(grain)
    rng = random.Random(737)
    for _ in range(485):
        x, y = rng.randrange(width), rng.randrange(height)
        if base.getpixel((x, y)) > 90:
            draw.ellipse((x, y, x + rng.randrange(1, 4), y + rng.randrange(1, 3)), fill=195)
    base.paste(72, (0, 0, width, height), grain)
    pigment = Image.new("RGBA", (width, height), "#F3D697")
    pigment.putalpha(base)
    return pigment


def chalk_write(s):
    crop = ease(_phase(s.p, 0, .61))
    reveal = _chalk_layers(s.title or "Make it clear").copy()
    width, height = reveal.size
    ImageDraw.Draw(reveal).rectangle((round(width * crop), 0, width, height), fill=(0, 0, 0, 0))
    s.paste(reveal, (.06, .28, .94, .49), fit="contain", back=True)
    underline = ease(_phase(s.p, .55, .36))
    if underline > 0:
        points = [(.19 + .61 * i / 16, .493 + .013 * math.sin(i * 1.45)) for i in range(1 + round(16 * underline))]
        if len(points) >= 2:
            s.line(points, "#F09564", width=7, back=True)
            s.line([(x, y + .008) for x, y in points], _shade("#FFE6AD", .58), width=2, back=True)


def deal_covers(s):
    count = min(max(len(s.images), 4), 6)
    offsets = [i - (count - 1) / 2 for i in range(count)]
    for index, spacing in enumerate(offsets):
        t = _phase(s.p, .04 + index * .085, .47)
        if t <= 0:
            continue
        position = _spring(t)
        xc = lerp(.50, .50 + .123 * spacing, position)
        yc = lerp(.63, .307 + .019 * abs(spacing) ** 1.6, ease(t))
        width = lerp(.095, .24, ease(t))
        height = lerp(.106, .32, ease(t))
        _card(s, (xc - width / 2, yc - height / 2, xc + width / 2, yc + height / 2),
              s.photo(index), angle=-15 * spacing * position, behind=True)
    if s.title:
        progress = ease(_phase(s.p, .44, .31))
        s.text(s.title, .50, .765, 27, _shade(s.ink, progress), align="center", max_width=.78)


@lru_cache(maxsize=24)
def _heat_tongues(phase):
    flame = Image.new("RGBA", (132, 165))
    canvas = ImageDraw.Draw(flame)
    angle = 2 * math.pi * phase / 24
    wavering = round(13 * math.sin(angle))
    pulse = round(12 * math.cos(angle * 2))
    canvas.polygon([(38, 156), (28, 128), (31, 101), (50, 76), (54, 42),
                    (64 + wavering, 9 + pulse), (77, 48), (71, 79), (91, 60),
                    (99, 105), (102, 132), (91, 151), (72, 162)], fill="#DA5A55")
    canvas.polygon([(44, 155), (39, 133), (54, 110), (54, 84), (65 + wavering // 2, 49),
                    (68, 91), (79, 83), (93, 120), (84, 147), (66, 162)], fill="#F09B59")
    canvas.polygon([(56, 156), (51, 135), (64, 117), (65 + wavering // 3, 101),
                    (72, 122), (82, 119), (75, 149), (66, 159)], fill="#FFE7A7")
    glow = Image.new("RGBA", flame.size, "#ED9561")
    glow.putalpha(flame.getchannel("A").filter(ImageFilter.GaussianBlur(12)).point(lambda x: x // 2))
    return Image.alpha_composite(glow, flame)


def thermal_title(s):
    t = _phase(s.p, .02, .37)
    settle = _spring(t)
    y = lerp(.14, .339, settle)
    size = round(56 + settle * 51)
    s.text(s.title or "HOT TAKE", .46, y, size, _shade("#FF804E", .85 * t),
           align="center", family="serif", max_width=.79, back=True, stroke=2)
    s.text(s.title or "HOT TAKE", .46, y - .006, size, _shade("#FFF8D8", t),
           align="center", family="serif", max_width=.79, back=True)
    if t <= 0:
        return
    s.paste(_heat_tongues(round(s.seconds * 15) % 24), (.812, .268, .940, .441),
            fit="contain", opacity=t, back=True)
    for n in range(19):
        phase = (s.seconds * (1.08 + n % 3 * .17) + n * .317) % 1
        spread = 1 - phase
        x = .868 + math.sin(phase * 8 + n) * (.011 + .033 * spread)
        particle_y = .441 - phase * .159
        w = .003 + .009 * spread
        shade = ("#FFF3B0", "#FFC05E", "#EF6457")[n % 3]
        s.ellipse((x - w, particle_y - w, x + w, particle_y + 2 * w),
                  _shade(shade, (1 - phase) * .90 * t), back=True)


@lru_cache(maxsize=96)
def _stencil(caption, color):
    width, height = 560, 170
    alpha = _raster_type(caption, width, height).point(lambda pixel: 255 - pixel)
    plate = Image.new("RGBA", (width, height), color)
    plate.putalpha(alpha)
    return plate


def negative_space(s):
    expansion = ease(_phase(s.p, .02, .48))
    word = s.subtitle.strip() or (s.labels[0] if s.labels else "FOCUS")
    face_y = s.face[1] if s.face else .45
    position = .59 if face_y < .58 else .16
    s.box((.047, position, .953, position + .116), _shade(s.bg, .84 * expansion), radius=9)
    s.text(s.title or "MAKE ROOM", .50, position + .077, 44, _shade(s.ink, expansion),
           align="center", max_width=.79)
    if expansion <= 0:
        return
    width = .84 * expansion
    s.paste(_stencil(word, s.accent), (.50 - width / 2, position + .138, .50 + width / 2, position + .269),
            fit="contain", opacity=expansion)
    s.line([(.078, position + .023), (.078 + .84 * expansion, position + .023)], _shade(s.secondary, expansion), width=3)


def rotating_marks(s):
    cap = min(len(s.images) or len(s.labels) or 4, 6)
    for i in range(cap):
        t = _phase(s.p, .03 + i * .067, .42)
        if t <= 0:
            continue
        launch = _spring(t)
        phi = 2 * math.pi * (i / cap + .46 * s.p)
        x = .50 + .332 * math.sin(phi) * launch
        y = .378 + .182 * math.cos(phi) * launch
        radius = .031 + (.042 + .021 * (math.cos(phi) + 1) / 2) * launch
        rect = (x - radius, y - radius * .73, x + radius, y + radius * .73)
        behind = math.cos(phi) < 0
        if s.images:
            tile = Image.new("RGBA", (160, 160), "#F9F2E5")
            art = s.photo(i).convert("RGBA")
            art.thumbnail((118, 118), Image.Resampling.LANCZOS)
            tile.alpha_composite(art, ((160 - art.width) // 2, (160 - art.height) // 2))
            s.paste(tile, rect, fit="contain", angle=18 * math.sin(phi), radius=13,
                    opacity=clamp(launch), back=behind)
        else:
            s.box(rect, _shade(s.ink, clamp(launch)), radius=13, back=behind)
            label = s.labels[i] if i < len(s.labels) else ("I", "II", "III", "IV", "V", "VI")[i]
            s.text(label, x, y, 25, s.bg, align="center", max_width=2 * radius - .02, back=behind)


def celebration_pop(s):
    hit = _phase(s.p, .06, .38)
    settle = _spring(hit)
    position = lerp(.06, .262, settle)
    s.text(s.title or "DONE", .50, position, round(64 + 40 * settle),
           _shade(s.ink, clamp(settle)), align="center", max_width=.87, stroke=2)
    burst = _phase(s.p, .19, .75)
    if not 0 < burst < 1:
        return
    rng = random.Random(220)
    palette = (s.accent, s.secondary, "#F0D479", "#E87576", "#ABEBDA")
    for n in range(36):
        phi = rng.uniform(-math.pi, math.pi)
        force = rng.uniform(.08, .49)
        x = .50 + math.cos(phi) * force * burst
        y = position + .60 * math.sin(phi) * force * burst + .19 * burst * burst
        angle = phi + burst * rng.uniform(4, 12)
        thickness = rng.uniform(.006, .019)
        color = _shade(palette[n % len(palette)], 1 - burst ** 2)
        s.line([(x, y), (x + thickness * math.cos(angle), y + thickness * math.sin(angle))],
               color, width=round(3 + 5 * (n % 4) / 3))


def motion_surge(s):
    face_x, face_y = s.face[:2] if s.face else (.50, .46)
    sweep = ease(_phase(s.p, .10, .67))
    settle = ease(_phase(s.p, .77, .23))
    amplitude = sweep * (1 - .30 * settle)
    enlarged = 1 + .53 * amplitude
    center_x = clamp(face_x + .045 * math.sin(s.p * math.pi), .24, .76)
    sharp = s.crop(enlarged, center_x, face_y)
    blur = math.sin(math.pi * clamp(sweep)) * (1 - settle)
    if blur > .05:
        smear = s.crop(max(1, enlarged - .125 * blur), center_x, face_y)
        sharper = s.crop(enlarged + .085 * blur, center_x, face_y)
        sharp = Image.blend(sharp, Image.blend(smear, sharper, .45), blur * .41)
    s.replace(sharp)
    for i, (x, y) in enumerate(((.08, .17), (.91, .21), (.11, .72), (.89, .79), (.18, .10), (.81, .91))):
        if blur <= .04:
            break
        dx, dy = x - .5, y - .53
        scale = blur * (.17 + .075 * (i % 3))
        s.line([(x, y), (x + scale * dx, y + scale * dy)], _shade(s.ink, .60 * blur), width=2)


PRESETS = {
    "over-the-shoulder-zoom": Preset(
        name="Two-Side Evidence", category="Comparison", draw=shoulder_comparison,
        use="Moves attention between two sides of the frame to compare evidence in a talking-head explanation.",
        needs=("paired labels or context", "observed series if drawing a chart"), timing="3–5 s over both comparison beats",
        caveat="Keep the speaker near center and verify that the crop leaves both evidence cards readable.", track=True),
    "messages": Preset(
        name="Message Ribbons", category="Interface", draw=message_ribbons,
        use="Reveals short messages in the order the story introduces them.",
        needs=("up to four approved excerpts",), timing="2.5–5 s, reveal one excerpt per beat",
        caveat="Use anonymous excerpts or labels when the message contains identifiable customer details.", track=True),
    "place-in-grid": Preset(
        name="Center Mosaic", category="Media", draw=center_grid,
        use="Turns a talk track into a nine-tile portfolio with the live speaker in the center.",
        needs=("owned thumbnails for outer tiles", "optional verified tile labels"), timing="3–5 s for a portfolio or proof beat",
        caveat="The outer slots use neutral frames if no thumbnails are supplied."),
    "tape-label": Preset(
        name="Field-Note Tape", category="Typography", draw=label_tape,
        use="Attaches a short editorial takeaway to the person speaking, with a tactile entrance.",
        needs=("short title",), timing="1–2.5 s when the point first lands",
        caveat="Check that the tape sits below the mouth and above captions.", track=True),
    "select-resize": Preset(
        name="Scale Marker", category="Interface", draw=scale_marker,
        use="Turns a verified result or short term into the focal point by visibly stretching its bounds.",
        needs=("verified value or text",), timing="1.5–3 s with the number in the voiceover",
        caveat="Add the unit or basis in the subtitle when the figure could be ambiguous.", track=True),
    "wave-trim": Preset(
        name="Waveform Cleanup", category="Audio", draw=waveform_cleanup,
        use="Shows the measured waveform and the result of excluding quiet bars from the display.",
        needs=("audible source track",), timing="3–5 s during an editing demonstration",
        caveat="The bars preview a cleanup strategy. Tightening speech requires a timeline edit.", audio=True),
    "huge-strike": Preset(
        name="Crossed-Out Assumption", category="Typography", draw=strike_type,
        use="Makes a claim visually prominent before rejecting it with a moving strike.",
        needs=("brief rejected idea",), timing="1.5–3 s, pass the strike on the rebuttal",
        caveat="Review the subject separation where the letters and strike run behind the speaker.", matte=True),
    "crayon-write": Preset(
        name="Chalk Underline", category="Typography", draw=chalk_write,
        use="Exposes a tactile handwritten-style phrase and underlines it as a teaching cue.",
        needs=("short title",), timing="2–4 s with one spoken takeaway",
        caveat="Use a simple phrase and check that the matte leaves enough text visible.", matte=True),
    "fan-build": Preset(
        name="Cover Deal", category="Media", draw=deal_covers,
        use="Deals portfolio covers one at a time to give a quick impression of range.",
        needs=("owned cover images",), timing="2.5–4 s, ideally on several short beats",
        caveat="Source-frame cards fill the fan when covers are absent. Swap in real covers for portfolio claims.", matte=True),
    "fire-word": Preset(
        name="Thermal Title", category="Typography", draw=thermal_title,
        use="Hits a strongly stated opinion with a warm title and a restrained burst of sparks.",
        needs=("one to three words",), timing="1.5–2.5 s on an emphasis or reveal",
        caveat="Keep surrounding footage restrained so the warm particles stay legible.", matte=True),
    "knockout-text": Preset(
        name="Negative-Space Type", category="Typography", draw=negative_space,
        use="Reveals the source footage through cut-out letters to introduce a second concept.",
        needs=("headline and cut-out keyword",), timing="2–3 s on two connected ideas",
        caveat="Use a distinct, moving or high-contrast part of the shot behind the cut-out for readability.", track=True),
    "logo-pop": Preset(
        name="Rotating Marks", category="Media", draw=rotating_marks,
        use="Moves owned identity marks around the speaker to visualize a group of projects or collaborators.",
        needs=("approved logos or short labels",), timing="3–5 s across a credits or proof beat",
        caveat="Use only logos the creator can publish. Neutral labels take the place of missing art.", matte=True),
    "confetti-slam": Preset(
        name="Celebration Pop", category="Motion", draw=celebration_pop,
        use="Marks a real milestone with a short title impact and a controlled particle burst.",
        needs=("verified milestone or title",), timing="1.5–2.7 s on the reveal or release",
        caveat="Keep the message short and check the first readable frame after the entrance."),
    "speed-ramp": Preset(
        name="Motion Surge", category="Motion", draw=motion_surge,
        use="Adds a ramped digital push and directional smear to emphasize a change in visual pace.",
        needs=(), timing="0.6–1.7 s around a focal action",
        caveat="Review faces and captions at peak crop. Change playback timing explicitly when the beat needs it.", track=True),
}
