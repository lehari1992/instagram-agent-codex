"""LeHari's original editorial, comparison, and cinematic motion presets."""

from math import cos, pi, sin

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from reel_preset_canvas import Preset, clamp, ease, lerp

BONE = "#F6F1E4"
INK = "#172636"
MIDNIGHT = "#111D2B"
COBALT = "#3554A4"
MINT = "#C6FACB"
COPPER = "#F6926A"
MIST = "#B2BEC8"
DUSK = "#253441"
RULE = "#415263"


def phase(s, start, span):
    return ease(clamp((s.p - start) / span))


def actor(s):
    if s.face:
        return s.face[0], s.face[1]
    return 0.5, 0.45


def statistic(s, default=None):
    value = s.value if s.value is not None else default
    if value is None:
        return None
    value = value * phase(s, 0.12, 0.67)
    if abs(value) >= 20:
        return f"{round(value):,}".replace(",", " ")
    return f"{value:.1f}".rstrip("0").rstrip(".")


def focus_mask(image, center, dimensions, feather):
    width, height = image.size
    x, y = center
    half_width, half_height = dimensions
    mask = Image.new("L", image.size)
    ImageDraw.Draw(mask).ellipse(
        ((x - half_width) * width, (y - half_height) * height,
         (x + half_width) * width, (y + half_height) * height),
        fill=255,
    )
    return mask.filter(ImageFilter.GaussianBlur(max(2, width * feather)))


def headline_box(s):
    x, y = actor(s)
    push = phase(s, 0, 0.17)
    release = phase(s, 0.69, 0.31)
    s.replace(s.crop(1 + 0.16 * push - 0.09 * release, x, y))
    move = 0.09 * (1 - phase(s, 0.025, 0.24))
    top = 0.13 + move
    s.box((0.11, top + 0.017, 0.92, top + 0.173), "#112435", radius=16)
    s.box((0.08, top, 0.89, top + 0.15), BONE, radius=16)
    s.box((0.08, top + 0.015, 0.094, top + 0.135), s.accent, radius=4)
    s.text(s.title or "Ovo vrijedi zapamtiti", 0.12, top + 0.062, 42, INK, max_width=0.73)
    if s.subtitle:
        s.text(s.subtitle, 0.12, top + 0.114, 19, COBALT, max_width=0.70)


def profile_wall(s):
    for index in range(min(len(s.images) or 6, 6)):
        row, column = divmod(index, 3)
        arrival = phase(s, index * 0.047, 0.28)
        if not arrival:
            continue
        x = 0.065 + column * 0.299
        y = 0.07 + row * 0.198 + (1 - arrival) * 0.12
        s.paste(s.photo(index), (x, y, x + 0.264, y + 0.173), radius=8,
                opacity=arrival, border=BONE, back=True)
        s.box((x + 0.021, y + 0.129, x + 0.10, y + 0.15), COPPER, radius=5, back=True)
    total = statistic(s, len(s.images) or None)
    if total is not None:
        x = 0.37 - (1 - phase(s, 0.31, 0.29)) * 0.24
        s.box((x, 0.693, x + 0.53, 0.822), MIDNIGHT, radius=21)
        s.text(total, x + 0.055, 0.746, 52, BONE, max_width=0.43)
        label = s.subtitle or ("Izabrani radovi" if s.value is None else "Ukupno")
        s.text(label, x + 0.057, 0.795, 17, s.accent, max_width=0.41)


def tier_list(s):
    rows = s.labels[:4] or ("Prvi izbor", "Vrijedi probati", "Za kasnije")
    drop = (1 - phase(s, 0, 0.25)) * 0.16
    top = 0.09 - drop
    bottom = top + 0.16 + 0.087 * len(rows)
    s.box((0.095, top, 0.905, bottom), BONE, radius=22)
    s.text(s.title or "Moj izbor", 0.145, top + 0.056, 34, INK, max_width=0.7)
    for index, label in enumerate(rows):
        y = top + 0.112 + index * 0.087
        s.box((0.139, y, 0.855, y + 0.071), ("#E2F4D8" if index == 0 else "#DCE0DC"), radius=10)
        s.text(f"{index + 1:02}", 0.164, y + 0.035, 18, COBALT, family="mono", max_width=0.15)
        s.text(label, 0.245, y + 0.035, 24, INK, max_width=0.586)
    enter = phase(s, 0.28, 0.40)
    x = lerp(0.81, 0.683, enter)
    y = lerp(bottom + 0.058, top + 0.119, enter)
    if s.images:
        s.paste(s.photo(0), (x, y, x + 0.128, y + 0.058), radius=6, border=INK)
    else:
        s.box((x, y, x + 0.126, y + 0.058), COPPER, radius=9)
        s.text("✓", x + 0.063, y + 0.028, 24, INK, align="center", max_width=0.12)


def broll_split(s):
    split = phase(s, 0, 0.30) * 0.49
    width, height = s.frame.size
    border = max(2, round(height * 0.006))
    top_height = int(height * split)
    if top_height <= border or height - top_height < 2:
        return
    result = Image.new("RGB", s.frame.size, s.accent)
    top_image = s.photo(0) if s.images else s.crop(1.28, *actor(s))
    top = ImageOps.fit(top_image.convert("RGB"), (width, top_height), method=Image.Resampling.LANCZOS)
    lower = ImageOps.fit(
        s.frame, (width, height - top_height - border), method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.4),
    )
    result.paste(top, (0, 0))
    result.paste(lower, (0, top_height + border))
    s.replace(result)
    y = max(0.1, split - 0.115)
    if split > 0.24:
        s.box((0.547, y, 0.92, y + 0.066), BONE, radius=12, outline=INK)
        if s.value is not None:
            amount = f"{s.value:,.2f}".rstrip("0").rstrip(".").replace(",", " ")
            tag = f"{amount} {s.subtitle}".strip()
        else:
            tag = s.title or "Detalj izbliza"
        s.text(tag, 0.584, y + 0.034, 22, INK, max_width=0.30)


def phone_fan(s):
    count = min(5, max(3, len(s.images)))
    span = phase(s, 0, 0.45)
    center = (count - 1) / 2
    for index in sorted(range(count), key=lambda i: -abs(i - center)):
        step = index - center
        cx = 0.5 + step * 0.14 * span
        y = 0.145 + 0.022 * abs(step) - 0.10 * (1 - span)
        angle = -12 * step * span
        bounds = (cx - 0.102, y, cx + 0.102, y + 0.229)
        s.paste(s.photo(index), bounds, radius=15, opacity=max(0.04, span), back=True,
                angle=angle, border=BONE)
    if s.title:
        s.text(s.title, 0.5, 0.705, 35, BONE, align="center",
               max_width=0.78, stroke=3)


def dot_reveal(s):
    release = phase(s, 0.48, 0.40)
    if release >= 0.999:
        return
    width, height = s.frame.size
    cols = 19
    rows = min(46, max(12, round(cols * height / width)))
    proxy_width = min(width, 420)
    proxy_height = max(1, round(height * proxy_width / width))
    grid = s.frame.resize((cols, rows), Image.Resampling.BOX)
    colors = grid.load()
    canvas = Image.new("RGB", (proxy_width, proxy_height), MIDNIGHT)
    draw = ImageDraw.Draw(canvas)
    dx, dy = proxy_width / cols, proxy_height / rows
    square = min(dx, dy)
    for iy in range(rows):
        for ix in range(cols):
            distance = (ix / cols * 0.56 + iy / rows * 0.44)
            growth = phase(s, distance * 0.43, 0.24)
            if growth <= 0:
                continue
            x, y = (ix + 0.5) * dx, (iy + 0.5) * dy
            radius = square * (0.14 + 0.44 * growth)
            color = tuple(min(255, int(v * 1.15 + 13)) for v in colors[ix, iy])
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), color)
    texture = canvas.resize((width, height), Image.Resampling.LANCZOS)
    s.replace(Image.blend(texture, s.frame, release))


def headline_wall(s):
    labels = s.labels[:5] or ((s.title,) if s.title else ("Istraži", "Provjeri", "Uporedi"))
    for index, label in enumerate(labels):
        start = index * 0.073
        motion = phase(s, start, 0.25)
        if not motion:
            continue
        x = (0.07 if index % 2 == 0 else 0.16) + (1 - motion) * (0.3 if index % 2 else -0.25)
        y = 0.115 + index * 0.069
        s.box((x, y, x + 0.75, y + 0.066), (BONE if index % 2 == 0 else "#D0DFEA"), radius=7, back=True)
        s.line([(x + 0.025, y + 0.014), (x + 0.093, y + 0.014)], COBALT, 3, back=True)
        s.text(label, x + 0.024, y + 0.039, 24, INK, max_width=0.688, back=True)
    value = statistic(s)
    if value is not None and s.p >= 0.40:
        y = 0.705 + (1 - phase(s, 0.40, 0.35)) * 0.07
        s.box((0.13, y, 0.86, y + 0.086), COPPER, radius=19)
        s.text(value, 0.2, y + 0.044, 40, INK, max_width=0.36)
        s.text(s.subtitle or "Ukupno", 0.845, y + 0.045, 19, INK,
               align="right", max_width=0.25)


def checklist(s):
    tasks = s.labels[:4] or ("Otvori", "Provjeri", "Potvrdi")
    y = 0.565 + (1 - phase(s, 0, 0.30)) * 0.06
    s.box((0.12, y, 0.89, y + 0.06 + len(tasks) * 0.055), MIDNIGHT, radius=18, outline=RULE)
    s.text(s.title or "Provjera", 0.165, y + 0.032, 27, BONE, max_width=0.65)
    for index, label in enumerate(tasks):
        row = y + 0.062 + index * 0.055
        done = phase(s, 0.20 + index * (0.56 / len(tasks)), 0.21)
        s.ellipse((0.167, row, 0.222, row + 0.039), (MINT if done > 0.25 else DUSK), outline=RULE)
        if done:
            x0 = 0.18
            s.line([(x0, row + 0.021), (lerp(x0, 0.192, done), row + lerp(0.021, 0.029, done))],
                   INK, 3)
            if done > 0.5:
                s.line([(0.192, row + 0.029), (lerp(0.192, 0.211, (done - 0.5) * 2), row + 0.012)],
                       INK, 3)
        s.text(label, 0.248, row + 0.021, 23, BONE, weight="regular", max_width=0.58)


def liquid_glass_graph(s):
    top = 0.592 + (1 - phase(s, 0.03, 0.29)) * 0.10
    s.box((0.116, top, 0.903, top + 0.236), (19, 35, 57, 217), radius=28, outline="#94C5CB")
    s.line([(0.157, top + 0.027), (0.859, top + 0.027)], "#93C0C6", 2)
    label = s.title or "Kretanje"
    s.text(label, 0.173, top + 0.059, 22, BONE, max_width=0.42)
    total = statistic(s)
    if total is not None:
        s.text(total, 0.85, top + 0.063, 39, MINT, align="right", max_width=0.35)
    for offset in (0.102, 0.138, 0.174, 0.208):
        s.line([(0.164, top + offset), (0.852, top + offset)], "#4F6979", 1)
    if len(s.points) < 2:
        return
    low, high = min(s.points), max(s.points)
    span = high - low
    coordinates = [
        (lerp(0.164, 0.852, index / (len(s.points) - 1)),
         top + lerp(0.202, 0.103, (value - low) / span if span else .5))
        for index, value in enumerate(s.points)
    ]
    reveal = phase(s, 0.19, 0.72) * (len(coordinates) - 1)
    whole = int(reveal)
    trail = coordinates[:whole + 1]
    if whole < len(coordinates) - 1:
        x, y = coordinates[whole]
        x2, y2 = coordinates[whole + 1]
        trail.append((lerp(x, x2, reveal - whole), lerp(y, y2, reveal - whole)))
    if len(trail) >= 2:
        s.line(trail, "#598F88", 11)
        s.line(trail, MINT, 4)
    x, y = trail[-1]
    s.ellipse((x - 0.012, y - 0.007, x + 0.012, y + 0.007), BONE)


def carousel_spin(s):
    count = min(7, max(5, len(s.images)))
    turn = 1.70 * pi * phase(s, 0, 1)
    depth_order = []
    for index in range(count):
        theta = turn + index * (2 * pi / count)
        depth_order.append((cos(theta), sin(theta), index))
    for z, x, index in sorted(depth_order):
        depth = (z + 1) * 0.5
        cx, cy = 0.5 + x * 0.36, 0.254 + depth * 0.060
        width, height = 0.077 + depth * 0.104, 0.102 + depth * 0.074
        s.paste(s.photo(index), (cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2),
                radius=10, opacity=0.40 + depth * 0.60, back=True, angle=-x * 9,
                border=s.accent if depth > 0.82 else BONE)
    if s.title:
        s.text(s.title, 0.5, 0.675, 34, BONE, align="center", max_width=0.78, stroke=3)


def match_cut(s):
    sheets = max(3, min(len(s.images) or 3, 6))
    index = min(sheets - 1, int(s.p * sheets))
    paper = (BONE, "#D7E4E9", "#F4D8CA")[index % 3]
    accent = (COBALT, "#2E746C", "#733D40")[index % 3]
    s.box((0.078, 0.075, 0.918, 0.604), paper, radius=6, back=True)
    s.line([(0.126, 0.138), (0.865, 0.138)], accent, 2, back=True)
    s.text(f"{index + 1:02}", 0.85, 0.115, 18, accent, align="right", family="mono",
           max_width=0.1, back=True)
    s.paste(s.photo(index), (0.13, 0.265, 0.43, 0.454), opacity=0.86, back=True)
    for row in range(5):
        y = 0.284 + row * 0.03
        right = 0.851 if (index + row) % 3 else 0.732
        s.line([(0.482, y), (right, y)], accent, 2, back=True)
    s.text(s.title or "KLJUČNA RIJEČ", 0.497, 0.206, 48, INK, align="center", family="serif",
           max_width=0.72, back=True)


def apple_toggles(s):
    # Angular controls and a separate on-state line make this a bespoke switchboard.
    states = s.labels[:4] or ("Snimi", "Uredi", "Objavi")
    top = 0.626 - (1 - phase(s, 0, 0.31)) * 0.068
    for index, item in enumerate(states):
        y = top + index * 0.052
        movement = phase(s, 0.17 + index * (0.56 / len(states)), 0.17)
        s.box((0.128, y, 0.882, y + 0.044), BONE, radius=7)
        s.text(item, 0.16, y + 0.023, 22, INK, max_width=0.50, weight="regular")
        s.box((0.698, y + 0.008, 0.853, y + 0.037), COBALT if movement > 0.5 else MIST, radius=4)
        x = lerp(0.716, 0.803, movement)
        s.box((x, y + 0.011, x + 0.034, y + 0.034), BONE if movement <= 0.5 else MINT, radius=3)
        if movement > 0.48:
            s.line([(0.706, y + 0.023), (0.754, y + 0.023)], BONE, 2)


def led_sign(s):
    x, y = actor(s)
    dark = phase(s, 0, 0.36)
    dim = ImageEnhance.Brightness(s.frame).enhance(1 - 0.54 * dark)
    mask = focus_mask(s.frame, (x, y + 0.05), (0.20, 0.23), 0.09)
    s.replace(Image.composite(s.frame, dim, mask))
    value = s.title or "IDEJA"
    typed = min(len(value), max(0, int(len(value) * phase(s, 0.12, 0.64) + 0.2)))
    if not typed:
        return
    s.box((0.10, 0.096, 0.90, 0.245), "#13202C", radius=15, outline="#6C9484", back=True)
    for iy in range(5):
        for ix in range(23):
            cx = 0.127 + ix * 0.034
            cy = 0.116 + iy * 0.025
            s.ellipse((cx, cy, cx + 0.004, cy + 0.003), "#2F574E", back=True)
    shown = value[:typed]
    s.text(shown, 0.5, 0.17, 55, "#749C72", align="center", family="mono",
           max_width=0.71, back=True, stroke=3)
    s.text(shown, 0.5, 0.17, 55, MINT, align="center", family="mono",
           max_width=0.71, back=True)
    color = MINT if int(s.seconds * 3) % 2 == 0 else "#426458"
    s.box((0.818, 0.208, 0.852, 0.211), color, radius=2, back=True)


def slow_push(s):
    # Ease into a stable reframing so the apparent focus follows the speaker.
    movement = phase(s, 0, 1)
    x, y = actor(s)
    subject = s.crop(1 + 0.23 * movement, x, y)
    if movement <= 0.005:
        s.replace(subject)
        return
    width, height = subject.size
    screen = subject.resize((max(4, width // 2), max(4, height // 2)),
                            Image.Resampling.BILINEAR)
    blurred = screen.filter(ImageFilter.GaussianBlur(max(1, 0.018 * width * movement)))
    blurred = blurred.resize(subject.size, Image.Resampling.BILINEAR)
    mask = focus_mask(subject, (x, y + 0.08), (0.22, 0.30), 0.10)
    s.replace(Image.composite(subject, blurred, mask))


PRESETS = {
    "headline-box": Preset(
        name="Udarni naslov", category="editorial", draw=headline_box,
        use="Bring a succinct claim into focus while keeping the speaker visible under the banner.",
        needs=("title",), timing="Place on the opening claim or turning point for 1.5–2.8 s.",
        caveat="Keep the title under two short lines and review margins for side panels.", track=True,
    ),
    "profile-wall": Preset(
        name="Zid radova", category="portfolio", draw=profile_wall,
        use="Establish the breadth of a portfolio quickly by revealing covers before the real tally.",
        needs=("images", "optional value"), timing="Start over proof of work and hold 2.8–4.5 s.",
        caveat="Provide permitted covers. Without a number it counts only the supplied images.", track=True, matte=True,
    ),
    "tier-list": Preset(
        name="Karte prioriteta", category="comparison", draw=tier_list,
        use="Make a recommendation legible by moving the selected item into the supplied priority list.",
        needs=("labels", "optional image"), timing="Give the rows and their selection 2.5–4 s.",
        caveat="Rows follow your order. Treat their ranking as editorial information.",
    ),
    "broll-split": Preset(
        name="Dokaz izbliza", category="comparison", draw=broll_split,
        use="Keep the speaker and an inspectable detail on screen while the same audio continues.",
        needs=("image or B-roll", "optional value"), timing="Show on the proof or product beat for 2.4–5 s.",
        caveat="Provide the supporting asset and real price if shown. The fallback shows an alternate crop.", track=True,
    ),
    "phone-fan": Preset(
        name="Lepeza ekrana", category="portfolio", draw=phone_fan,
        use="Represent several examples as a quick visual set while the presenter keeps explaining.",
        needs=("images",), timing="Build the fan across the first second, then hold 1–2 s.",
        caveat="Use strong covers whose silhouettes survive a small size. Without them the current shot is repeated.", matte=True, track=True,
    ),
    "dot-reveal": Preset(
        name="Mreža svjetla", category="transition", draw=dot_reveal,
        use="Reveal the actual shot from a coarse luminous grid to motivate a clean scene entrance.",
        timing="Allocate 0.8–1.4 s at a scene opening or on an audio beat.",
        caveat="High-detail texture becomes readable after the reveal, so place key text later.",
    ),
    "headline-wall": Preset(
        name="Zid izjava", category="editorial", draw=headline_wall,
        use="Stack supporting headlines and then foreground an optional verified total.",
        needs=("labels", "optional value"), timing="Use 2.8–4.8 s after the user makes a claim.",
        caveat="Keep each headline short and include a total only if it is supported.", matte=True, track=True,
    ),
    "checklist": Preset(
        name="Koraci provjere", category="instruction", draw=checklist,
        use="Give the audience a stable list and tick each instruction as the presenter reaches it.",
        needs=("labels",), timing="Set one beat per step over 2.8–5.2 s.",
        caveat="Long instructions fit better as a following card or Reel.",
    ),
    "liquid-glass-graph": Preset(
        name="Kriva pod staklom", category="data", draw=liquid_glass_graph,
        use="Reveal a supplied numeric trend separately from the host's delivery and show its headline value.",
        needs=("points", "optional value"), timing="Use 2.5–4.5 s for the path and the final hold.",
        caveat="Add units in the title. Without points the card shows no plotted series.",
    ),
    "carousel-spin": Preset(
        name="Orbitalna galerija", category="portfolio", draw=carousel_spin,
        use="Give related visuals a clear pass through a foreground slot during a short narrated sequence.",
        needs=("images",), timing="Allow 2.7–4.5 s so at least three covers move past the front.",
        caveat="Choose image-led covers because text on the receding tiles gets small.", matte=True, track=True,
    ),
    "match-cut": Preset(
        name="Riječ kroz izdanja", category="transition", draw=match_cut,
        use="Use locked text placement to connect abrupt editorial changes around a key term.",
        needs=("title", "optional images"), timing="Align the first cut with the keyword and use 1.2–2.7 s.",
        caveat="Use supplied material for any source claims. The decorative lines are not quotations.", matte=True, track=True,
    ),
    "apple-toggles": Preset(
        name="Panel prekidača", category="instruction", draw=apple_toggles,
        use="Animate a finite set of decisions or settings one by one as the speaker explains them.",
        needs=("labels",), timing="Use 2.2–4 s and keep the last on-state readable.",
        caveat="Use short action labels and clear whether the states are illustrative.",
    ),
    "led-sign": Preset(
        name="Svjetlosni natpis", category="editorial", draw=led_sign,
        use="Darken the setting while a compact illuminated sign spells out the key word.",
        needs=("title",), timing="Time the final letter to the spoken word and allow 1.8–3.2 s.",
        caveat="Long strings shrink to fit. A dark base and a stable face preserve separation.", matte=True, track=True,
    ),
    "slow-push": Preset(
        name="Tihi prilaz", category="camera", draw=slow_push,
        use="Focus attention on an emotional or high-value statement with a quiet push and soft room falloff.",
        timing="Use a 2.5–5 s clean take with enough space around the speaker.",
        caveat="The optical falloff is approximate and can soften props near the frame edge.", track=True,
    ),
}
