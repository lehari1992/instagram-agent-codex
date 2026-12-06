"""Editorial motion layouts for talking-head reels."""

from functools import lru_cache

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from reel_preset_canvas import Preset, clamp, color, ease, lerp


PAPER = "#FAF3E8"
INK = "#242019"
RUST = "#A94838"
PEACH = "#FFC0A7"
PLUM = "#25171B"


def rgba(swatch, opacity):
    return (*color(swatch)[:3], round(255 * clamp(opacity)))


def enter(scene, delay=0, duration=.42):
    return ease((scene.seconds - delay) / duration)


def settle(scene, delay=0, duration=.44):
    travel = clamp((scene.seconds - delay) / duration) - 1
    return 1 + 2.25 * travel ** 3 + 1.25 * travel ** 2


def face_top(scene):
    _, center, _, height = scene.face or (.50, .48, .21, .20)
    return clamp(center - height * .52, .16, .65)


@lru_cache(maxsize=20)
def scrim_mask(height, falloff):
    return Image.frombytes("L", (1, height), bytes(
        round(255 * (1 - ease(y / falloff))) for y in range(height)
    ))


def top_scrim(scene, swatch, strength, reaches):
    mask = scrim_mask(scene.height, max(1, round(scene.height * reaches)))
    mask = mask.point([round(value * clamp(strength)) for value in range(256)]).resize(scene.frame.size)
    scene.replace(Image.composite(Image.new("RGB", scene.frame.size, swatch), scene.frame, mask))


def shadowed_text(scene, value, x, y, size, opacity, family, max_width):
    scene.text(value, x, y + scene.pixels(1.5) / scene.height, size, rgba(PLUM, opacity * .76),
               family=family, weight="regular", max_width=max_width)
    scene.text(value, x, y, size, rgba(PAPER, opacity), family=family, weight="regular", max_width=max_width)


def editorial_reveal(scene):
    title, subtitle = scene.title.strip(), scene.subtitle.strip()
    if not (title or subtitle):
        return
    reveal = enter(scene, .04, .36)
    late = enter(scene, .16, .46)
    room = face_top(scene)
    title_y = clamp(room - .09, .112, .205)
    ghost_y = min(.41, max(title_y + .056, room + .055))
    top_scrim(scene, PLUM, .65 * reveal, ghost_y + .09)

    if subtitle:
        scene.text(subtitle, lerp(.56, .50, late), ghost_y + .027 * (1 - late), 97,
                   rgba(PEACH, .88 * late), align="center", family="italic", weight="regular",
                   max_width=.85, back=True)
    scene.text(title, .09, title_y + .045 * (1 - settle(scene, .09)), 92,
               rgba(PAPER, reveal), family="condensed", weight="black", max_width=.80)
    stroke_y = title_y - min(.064, .095 * scene.width / scene.height)
    scene.line(((.09, stroke_y), (.09 + .118 * reveal, stroke_y)), rgba(PEACH, reveal), 2)
    if scene.labels:
        scene.text(scene.labels[0], .231, stroke_y, 13, rgba(PAPER, late * .92),
                   family="mono", weight="regular", max_width=.64)


def glass_card(scene, rect, opacity, warm):
    padding = scene.pixels(28, 2)
    left, top, right, bottom = scene.rect(rect)
    width, height = right - left, bottom - top
    if min(width, height) < 2:
        return
    backdrop = scene.frame.crop((left - padding, top - padding, right + padding, bottom + padding))
    backdrop = backdrop.filter(ImageFilter.GaussianBlur(scene.pixels(13)))
    backdrop = backdrop.crop((padding, padding, padding + width, padding + height))
    tint = "#F4DFCF" if warm else "#F8F6F0"
    frost = Image.blend(backdrop, Image.new("RGB", backdrop.size, tint), .73)
    x0, y0, x1, y1 = rect
    scene.box((x0 + .005, y0 + .003, x1 + .005, y1 + .003), rgba(PLUM, .27 * opacity), radius=15)
    scene.paste(frost, rect, radius=15, fit="stretch", opacity=opacity, border="#FFF9F0")


def frosted_inbox(scene):
    messages = tuple(str(item) for item in scene.labels[:3] if str(item).strip())
    if not messages:
        messages = tuple(text for text in (scene.title.strip(), scene.subtitle.strip()) if text)
    if not messages:
        return
    room = face_top(scene)
    card_height = min(.067, .124 * scene.width / scene.height)
    above = .091 + len(messages) * (card_height + .011) < room + .016
    if above:
        top = .108
    else:
        _, center, _, height = scene.face or (.50, .48, .21, .20)
        top = clamp(center + height * .58 + .029, .49, .74 - len(messages) * (card_height + .011))
    if scene.title and scene.title not in messages:
        title_fade = enter(scene, .01, .24)
        shadowed_text(scene, scene.title.upper(), .108, top - .025 + .012 * (1 - title_fade),
                      15, title_fade, "mono", .72)

    for index, message in enumerate(messages):
        alpha = enter(scene, .12 + index * .17, .34)
        if alpha <= 0:
            continue
        direction = 1 if index % 2 == 0 else -1
        slide = (1 - settle(scene, .12 + index * .17, .45)) * direction
        x = .104 + index * .049 - .097 * slide
        y = top + index * (card_height + .011) + .030 * abs(slide)
        width = clamp(.40 + len(message) * .012, .51, .72) - .027 * index
        glass_card(scene, (x, y, x + width, y + card_height), alpha, warm=index == 0)
        dot = .0085
        half_height = min(dot * scene.width / scene.height, card_height * .24)
        center = y + card_height * .50
        scene.ellipse((x + .043 - dot, center - half_height, x + .043 + dot, center + half_height),
                      rgba(RUST if index == 0 else "#646B56", alpha))
        scene.text(message, x + .077, center, 24, rgba(INK, alpha), family="sans", weight="semibold",
                   max_width=width - .10)


def editorial_split(scene):
    headline = scene.title.strip()
    subtitle = scene.subtitle.strip()
    if not (headline or subtitle):
        return
    ratio = scene.height / scene.width
    target_panel = .45 if ratio > 1.35 else .49
    exit_span = min(.36, scene.duration * .26)
    leave = 1 - ease((scene.seconds - scene.duration + exit_span) / exit_span) if exit_span else 0
    panel = target_panel * enter(scene, 0, .54) * leave
    panel_pixels = round(scene.height * panel)
    if not panel_pixels:
        return
    remaining = scene.height - panel_pixels
    _, center, _, _ = scene.face or (.50, .48, .21, .20)
    source_y = round(clamp(center * scene.height - .42 * remaining, 0, panel_pixels))
    subject = scene.frame.crop((0, source_y, scene.width, source_y + remaining))
    frame = Image.new("RGB", scene.source.size, PAPER)
    frame.paste(subject, (0, panel_pixels))
    scene.replace(frame)

    preface = enter(scene, .12, .28) * leave
    primary = enter(scene, .19, .47) * leave
    secondary = enter(scene, .35, .40) * leave
    lines = len(headline.splitlines())
    title_space = .30 * panel_pixels / scene.unit / (1.06 * max(1, lines))
    title_size = min(99, 64 * ratio, title_space)
    subtitle_size = min(43, 26 * ratio)
    scene.line(((.09, panel * .25), (.09 + .76 * preface, panel * .25)), rgba(RUST, .58 * preface), 1)
    if scene.labels:
        scene.text(scene.labels[0].upper(), .09, panel * .185, 14, rgba(RUST, preface),
                   family="mono", weight="regular", max_width=.76)
    scene.text(headline, .087, panel * (.48 + .08 * (1 - primary)), title_size, rgba(INK, primary),
               family="condensed", weight="black", max_width=.78)
    scene.text(subtitle, .09, panel * (.746 + .10 * (1 - secondary)), subtitle_size, rgba(RUST, secondary),
               family="italic", weight="regular", max_width=.78)
    scene.line(((0, panel), (1, panel)), rgba(PEACH, preface * .79), 2)


def contrast_stamp(scene):
    headline = scene.title.strip()
    subtitle = scene.subtitle.strip()
    if not (headline or subtitle):
        return
    arrival = enter(scene, 0, .26)
    departure = ease((scene.seconds - max(.56, scene.duration - .26)) / .26)
    pulse = arrival * (1 - departure)
    grayscale = ImageOps.colorize(ImageOps.grayscale(scene.frame), "#1F191A", "#F3DFCF")
    grayscale = ImageEnhance.Contrast(grayscale).enhance(1.10)
    scene.replace(Image.blend(scene.frame, grayscale, .74 * pulse))
    top_scrim(scene, PLUM, .33 * pulse, .42)

    head_top = face_top(scene)
    y = clamp(head_top - .106, .10, .22) + .040 * (1 - settle(scene, .034, .38))
    width = clamp(.32 + len(headline) * .015, .48, .78)
    start = .10
    half_height = min(.051, .090 * scene.width / scene.height)
    panel = enter(scene, .035, .26) * (1 - departure)
    underline = enter(scene, .15, .37) * (1 - departure)
    scene.box((start, y - half_height, start + width, y + half_height), rgba(RUST, panel), radius=3)
    stamp_size = min(70, 1.88 * half_height * scene.height / scene.unit)
    scene.text(headline.upper(), start + .028, y, stamp_size * (.91 + .09 * settle(scene, .025, .42)),
               rgba(PAPER, panel), family="condensed", weight="black", max_width=width - .058)
    line_y = y + half_height + .011
    scene.line(((start, line_y), (start + width * underline, line_y)), rgba(PEACH, underline), 3)
    shadowed_text(scene, subtitle, start, min(.30, line_y + .024), 24, underline, "italic", .77)


PRESETS = {
    "editorial-reveal": Preset(
        "editorial-reveal", "typography", editorial_reveal, "Give a short opening hook a layered editorial title.",
        needs=("title",), timing="1.2–2.2 s", caveat="Keep the headline to a few words. The optional italic line uses the subject matte.",
        track=True, matte=True,
    ),
    "frosted-inbox": Preset(
        "frosted-inbox", "interface", frosted_inbox, "Reveal up to three genuine replies or examples over live glass.",
        needs=("labels",), timing="1.6–3 s", caveat="Provide short message text as labels.", track=True,
    ),
    "editorial-split": Preset(
        "editorial-split", "layout", editorial_split, "Give a clear claim or takeaway an animated magazine layout.",
        needs=("title",), timing="1.5–3 s", caveat="Reserve space for captions in the card or below the face.", track=True,
    ),
    "contrast-stamp": Preset(
        "contrast-stamp", "typography", contrast_stamp, "Punctuate a brief rebuttal with a warm monochrome accent.",
        needs=("title",), timing="0.8–1.35 s", caveat="Use a short label so the stamp is readable at speed.", track=True,
    ),
}
