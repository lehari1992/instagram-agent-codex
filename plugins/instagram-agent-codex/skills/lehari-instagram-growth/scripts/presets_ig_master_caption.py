"""Face-aware kinetic typography for short spoken highlights."""

from dataclasses import dataclass
import unicodedata

from PIL import Image, ImageDraw, ImageFilter

from reel_preset_canvas import Preset, clamp, color, ease, lerp


STYLES = {"glow", "block", "plain"}
POSITIONS = {"auto", "left", "right", "lower"}


@dataclass(frozen=True)
class TextRow:
    text: str
    font: object
    baseline: int
    width: int


def opacity(swatch, amount):
    return (*color(swatch)[:3], round(255 * clamp(amount)))


def luminance(swatch):
    channels = (value / 255 for value in color(swatch)[:3])
    linear = (value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4
              for value in channels)
    return sum(weight * value for weight, value in zip((.2126, .7152, .0722), linear))


def contrast(first, second):
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + .05) / (darker + .05)


def readable(preferred, background, ratio):
    if contrast(preferred, background) >= ratio:
        return preferred
    return max(("#FAF8F2", "#14131A"), key=lambda swatch: contrast(swatch, background))


def spaces(scene, position):
    bottom = .82 if scene.height > scene.width else .90
    left, top, right = .067, .083, .87
    if scene.face is None:
        if position in {"right", "left"}:
            side = (.53, top, right, bottom) if position == "right" else (left, top, .49, bottom)
            yield position, side, .53
        elif position == "auto":
            # With no reliable face location, reserve the center of the shot for the speaker.
            yield "lower", (left, .66, right, bottom), .75
        else:
            yield "lower", (left, .55, right, bottom), .70
        return

    x, y, width, height = scene.face
    face_left, face_right = x - width * .64 - .022, x + width * .64 + .022
    face_top, face_bottom = y - height * .66 - .018, y + height * .66 + .018
    choices = {
        "left": ((left, top, min(right, face_left), bottom), y),
        "right": ((max(left, face_right), top, right, bottom), y),
        "lower": ((left, max(.50, face_bottom), right, bottom), .69),
        "upper": ((left, top, right, min(.48, face_top)), .24),
    }
    side = "left" if x >= .46 else "right"
    if position in {"left", "right"}:
        side = position
    other = "left" if side == "right" else "right"
    if position == "lower":
        order = ("lower", side, other, "upper")
    elif position == "auto":
        order = (side, other, "lower", "upper")
    else:
        order = (side, "lower", other, "upper")
    for mode in order:
        bounds, anchor = choices[mode]
        yield mode, bounds, anchor


def split_title(title, font, width):
    words = title.split()
    numeric = all(value.isdecimal() or value in " .,+−-%€$£¥" for value in title)
    if len(words) < 2 or numeric or font.getlength(title) <= width:
        return (title,)
    breaks = ((" ".join(words[:index]), " ".join(words[index:])) for index in range(1, len(words)))
    return min(breaks, key=lambda lines: max(font.getlength(line) for line in lines))


def text_rows(scene, title, lead, width, height, heading_size):
    heading = scene.typeface(heading_size, "condensed", "black", title)
    lines = split_title(title, heading, width)
    actual_width = max(heading.getlength(line) for line in lines)
    if actual_width > width:
        heading_size = max(2, int(heading_size * width / actual_width))
        heading = scene.typeface(heading_size, "condensed", "black", title)

    rows = []
    cursor = 0
    if lead:
        size = max(scene.pixels(16, 2), round(heading_size * .37))
        font = scene.typeface(size, "caption", "semibold", lead)
        actual_width = font.getlength(lead)
        if actual_width > width:
            size = max(2, int(size * width / actual_width))
            font = scene.typeface(size, "caption", "semibold", lead)
        left, top, right, bottom = font.getbbox(lead, anchor="ls")
        rows.append(TextRow(lead, font, -top, right - min(0, left)))
        cursor = bottom - top + scene.pixels(6, 2)

    for line in lines:
        left, top, right, bottom = heading.getbbox(line, anchor="ls")
        rows.append(TextRow(line, heading, cursor - top, right - min(0, left)))
        cursor += bottom - top + scene.pixels(4, 1)
    content_width = max(row.width for row in rows)
    if content_width > width or cursor > height:
        return None
    return rows, content_width, cursor, heading_size


def caption_layout(scene, title, lead, position, padding):
    primary_size = scene.pixels(73, 12)
    if any(character.isdecimal() for character in title) and len(title) <= 8:
        primary_size = scene.pixels(90, 14)
    best = None
    minimum = scene.pixels(31, 10)
    for mode, bounds, anchor in spaces(scene, position):
        left, top, right, bottom = scene.rect(bounds)
        width = min(right - left, round(scene.width * .74)) - padding * 2
        height = bottom - top - padding * 2
        if min(width, height) <= 0:
            continue
        size = min(primary_size, max(minimum, round(height * .82)))
        fit = text_rows(scene, title, lead, width, height, size)
        if fit is None:
            fit = text_rows(scene, title, lead, width, height, max(2, size * 2 // 3))
        if fit is None:
            continue
        rows, ink_width, ink_height, fitted_size = fit
        box_width, box_height = ink_width + padding * 2, ink_height + padding * 2
        x = right - box_width if mode == "right" else left
        y = round(clamp(anchor * scene.height - box_height / 2, top, bottom - box_height))
        placed = rows, (x, y, box_width, box_height), (left, top, right, bottom), mode
        if fitted_size >= minimum:
            return placed
        if best is None or fitted_size > best[0]:
            best = fitted_size, placed
    return best[1] if best else None


def draw_letter_reveal(layer, row, x, y, elapsed, fill, edge, width):
    amount = clamp((elapsed - .105) / .29)
    if amount <= 0:
        return
    draw = ImageDraw.Draw(layer)
    draw.text((x, y), row.text, font=row.font, anchor="ls", fill=fill,
              stroke_width=width, stroke_fill=edge)
    if amount < 1:
        # Keep the shaped word intact and uncover the successive character widths.
        steps = [0]
        steps.extend(index for index, character in enumerate(row.text[1:], 1)
                     if not unicodedata.combining(character))
        steps.append(len(row.text))
        step = amount * (len(steps) - 1)
        index = int(step)
        left = row.font.getlength(row.text[:steps[index]])
        right = row.font.getlength(row.text[:steps[index + 1]])
        cut = round(x + lerp(left, right, ease(step - index)))
        draw.rectangle((cut, 0, layer.width, layer.height), fill=(0, 0, 0, 0))


def draw_headline(size, rows, padding, elapsed, accent, backdrop, outline):
    layered = Image.new("RGBA", size)
    if len(rows) == 1 and len(rows[0].text.split()) == 1:
        row = rows[0]
        arrival = ease((elapsed - .105) / .125)
        draw_letter_reveal(layered, row, padding, padding + row.baseline,
                           elapsed, opacity(accent, arrival), opacity(backdrop, arrival * .96), outline)
        return layered

    draw = ImageDraw.Draw(layered)
    index = 0
    for row in rows:
        offset = 0
        for word in row.text.split():
            start = row.text.find(word, offset)
            x = padding + round(row.font.getlength(row.text[:start]))
            arrival = ease((elapsed - .105 - min(index * .045, .27)) / .16)
            y = padding + row.baseline + round(row.font.size * .19 * (1 - arrival))
            if arrival > 0:
                draw.text((x, y), word, font=row.font, anchor="ls", fill=opacity(accent, arrival),
                          stroke_width=outline, stroke_fill=opacity(backdrop, arrival * .96))
            offset = start + len(word)
            index += 1
    return layered


def kinetic_caption(scene):
    title = " ".join(unicodedata.normalize("NFC", scene.title).split())
    lead = " ".join(scene.subtitle.split())
    if not title or scene.duration <= 0:
        return
    style = scene.labels[0].strip().casefold() if scene.labels else "glow"
    position = scene.labels[1].strip().casefold() if len(scene.labels) > 1 else "auto"
    style = style if style in STYLES else "glow"
    position = position if position in POSITIONS else "auto"
    padding = scene.pixels(13 if style != "plain" else 9, 3)
    layout = caption_layout(scene, title, lead, position, padding)
    if layout is None:
        lead = ""
        padding = scene.pixels(5, 2)
        layout = caption_layout(scene, title, lead, position, padding)
    if layout is None:
        return

    rows, (x, y, width, height), safe, mode = layout
    elapsed = scene.seconds / min(1, scene.duration / .83)
    exit_window = min(.24, scene.duration * .24)
    leave = ease((scene.seconds - scene.duration + exit_window) / exit_window)
    arrival = ease(elapsed / .19)
    alpha = arrival * (1 - leave)
    if alpha <= 0:
        return

    backdrop = scene.accent if style == "block" else readable(scene.bg, scene.accent, 3.3)
    highlight = readable(scene.ink, backdrop, 4.5) if style == "block" else scene.accent
    lead_fill = readable(scene.ink, backdrop, 4.5)
    panel = Image.new("RGBA", (width, height))
    if style == "block":
        ImageDraw.Draw(panel).rounded_rectangle(
            (0, 0, width - 1, height - 1), radius=scene.pixels(8, 2), fill=opacity(backdrop, .96),
        )
    elif style == "glow":
        feather = scene.pixels(8, 2)
        inset = min(feather * 2, (min(width, height) - 1) // 3)
        scrim = Image.new("L", panel.size)
        ImageDraw.Draw(scrim).rounded_rectangle(
            (inset, inset, width - 1 - inset, height - 1 - inset),
            radius=scene.pixels(20, 2), fill=178,
        )
        panel = Image.new("RGBA", panel.size, opacity(backdrop, 1))
        panel.putalpha(scrim.filter(ImageFilter.GaussianBlur(feather)))
    outline = scene.pixels({"plain": 1.1, "glow": .75, "block": .45}[style])
    primary = draw_headline(panel.size, rows[1:] if lead else rows, padding,
                            elapsed, highlight, backdrop, outline)
    if style == "glow":
        bloom = primary.getchannel("A").filter(ImageFilter.GaussianBlur(scene.pixels(7, 1)))
        glow = Image.new("RGBA", panel.size, opacity(highlight, 1))
        glow.putalpha(bloom.point([round(value * .55) for value in range(256)]))
        panel.alpha_composite(glow)
    if lead:
        row = rows[0]
        ImageDraw.Draw(panel).text(
            (padding, padding + row.baseline), row.text, font=row.font, anchor="ls",
            fill=opacity(lead_fill, 1), stroke_width=outline, stroke_fill=opacity(backdrop, .97),
        )
    panel.alpha_composite(primary)

    settle = ease((elapsed - .12) / .39)
    pulse = ease(1 - abs(elapsed - .30) / .14)
    scale = .93 + .07 * settle + .035 * pulse
    width, height = round(width * scale), round(height * scale)
    direction = 1 if mode == "right" else -1
    x += direction * scene.pixels(12) * (1 - arrival)
    y += scene.pixels(10) * (1 - arrival) - scene.pixels(9) * leave
    x = round(clamp(x, safe[0], safe[2] - width))
    y = round(clamp(y, safe[1], safe[3] - height))
    scene.paste(panel, (x / scene.width, y / scene.height,
                        (x + width) / scene.width, (y + height) / scene.height),
                fit="stretch", opacity=alpha)


PRESETS = {
    "kinetic-caption": Preset(
        "kinetic-caption", "typography", kinetic_caption,
        "Reveal a short standout phrase or number beneath a small lead-in.",
        needs=("title",), timing="0.9–2 s",
        caveat="Use one to five words. Labels select glow, block, or plain, then auto, left, right, or lower.",
        track=True,
    ),
}
