"""Editorial cards, face-aware moves, reveals, comparison, and social cues."""

from math import cos, pi, sin

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from reel_preset_canvas import Preset, clamp, ease, lerp


def _face(scene):
    return scene.face or (.50, .45, .25, .30)


def _window(p, lead=.16, tail=.12):
    return ease(clamp(p / lead)) * ease(clamp((1 - p) / tail))


def _rect(x, y, w, h):
    return x - w / 2, y - h / 2, x + w / 2, y + h / 2


def _postcard(scene, index, x, y, width, height, angle=0, back=False):
    scene.paste(
        scene.photo(index), _rect(x, y, width, height),
        fit="cover", radius=10, angle=angle, border=scene.ink, back=back,
    )


def editorial_stack(s):
    """Overlap stills along two skewed rails, leaving the center open."""
    cx, cy, _, _ = _face(s)
    top = clamp(cy - .19, .16, .40)
    slots = ((.08, .29, 14), (.93, .25, -14), (.20, .12, 11), (.80, .09, -10), (.48, .05, -4))
    for index, (x, dy, tilt) in enumerate(slots):
        reveal = ease(clamp((s.p - .05 - index * .078) / .23))
        if not reveal:
            continue
        x = clamp(x + (cx - .5) * .22, .06, .94)
        y = top + dy
        width = lerp(.13, .24, reveal)
        height = width * .98
        x = lerp(-.20 if x < .5 else 1.20, x, reveal)
        _postcard(s, index, x, y, width, height, tilt * reveal, back=True)
        stripe = _rect(x, y + height * .41, width * .64, .006)
        s.box(stripe, s.accent, radius=2, back=True)
    if s.title:
        s.text(s.title, .5, .78, 30, s.ink, align="center", max_width=.76)


def story_index(s):
    """Introduce each index on a stepped graphic path."""
    _, cy, _, _ = _face(s)
    y = clamp(cy - .18, .16, .40)
    labels = s.labels[:4] or ("", "", "")
    step = min(.22, .78 / len(labels))
    origin = .5 - step * (len(labels) - 1) / 2
    for index, label in enumerate(labels):
        reveal = ease(clamp((s.p - .07 - .13 * index) / .26))
        if not reveal:
            continue
        x = origin + index * step
        baseline = y + .035 * abs(index - (len(labels) - 1) / 2) - .125 * (1 - reveal)
        width = (.14 if len(labels) == 4 else .17) * (.62 + reveal * .38)
        s.box(_rect(x, baseline, width, .125 * reveal), s.bg, radius=12, outline=s.accent, width=2, back=True)
        if reveal > .28:
            s.text(f"{index + 1:02}", x, baseline, 39, s.accent, align="center", back=True)
        if label and reveal > .69:
            s.text(label, x, baseline + .073, 18, s.ink, align="center", max_width=width * 1.1, back=True)


def _corners(s, rect, color):
    x0, y0, x1, y1 = rect
    lx, ly = (x1 - x0) * .21, (y1 - y0) * .20
    for x, y, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        s.line([(x + sx * lx, y), (x, y), (x, y + sy * ly)], color, width=4)


def subject_lock(s):
    """Reframe toward the face and draw a reticle in the transformed crop."""
    x, y, w, h = _face(s)
    engage = _window(s.p, .23, .18)
    zoom = 1 + .19 * engage
    half = .5 / zoom
    guide_x = clamp(lerp(.5, x, engage * .76), half, 1 - half)
    guide_y = clamp(lerp(.5, y, engage * .38), half, 1 - half)
    s.replace(s.crop(zoom, guide_x, guide_y))
    tx, ty = .5 + (x - guide_x) * zoom, .5 + (y - guide_y) * zoom
    breath = .01 + .012 * (1 - engage)
    rect = _rect(tx, ty, min(.80, w * zoom + .09 + breath), min(.80, h * zoom + .06 + breath))
    color = s.accent if s.face else s.muted
    _corners(s, rect, color)
    s.ellipse(_rect(tx, rect[1] - .018, .013, .013), color)
    if s.title:
        s.text(s.title, tx, rect[1] - .042, 16, color, align="center", max_width=.45)


def around_the_point(s):
    """Give cards perspective size and a different layer on the far part of an ellipse."""
    cx, cy, w, _ = _face(s)
    cx = clamp(cx, .31, .69)
    cy = clamp(cy - .045, .27, .62)
    count = min(5, max(3, len(s.images)))
    radius = min(.38, max(.29, w * 1.30))
    phase = -pi * .55 + 2 * pi * s.p
    enter = .65 + .35 * ease(clamp(s.p / .19))
    orbs = []
    for index in range(count):
        angle = phase + index * 2 * pi / count
        front = sin(angle)
        orbs.append((front, index, cx + cos(angle) * radius * enter, cy + front * .18, angle))
    for front, index, x, y, angle in sorted(orbs):
        width = .18 + .05 * front
        _postcard(s, index, x, y, width, width * .91, cos(angle) * 13, back=True)
    if s.title:
        s.text(s.title, cx, min(.85, cy + .29), 26, s.ink, align="center", max_width=.70)


def beat_punch(s):
    """Advance the crop fast, then allow the shot to breathe."""
    x, y, _, _ = _face(s)
    attack = ease(clamp(s.p / .22))
    release = ease(clamp((1 - s.p) / .62))
    level = attack * release
    s.replace(s.crop(1 + .19 * level, lerp(.5, x, .55), lerp(.5, y, .34)))


def word_stage(s):
    """Bring a single word onto the back plane with a brief overshoot."""
    _, cy, _, _ = _face(s)
    reveal = ease(clamp(s.p / .24))
    slide = .29 * (1 - reveal)
    target = clamp(cy - .075, .21, .52)
    y = target - slide + .021 * sin(pi * min(1, reveal))
    s.box((0, y - .057, 1, y + .057), (16, 22, 34, 180), back=True)
    s.text(s.title or "FOKUS", .5, y, 102, s.accent, align="center", family="serif",
           max_width=.93, back=True, stroke=1)
    if s.subtitle and s.p > .21:
        s.text(s.subtitle, .5, .76, 23, s.ink, align="center", max_width=.75)


def _roundlight(image, x, y, xradius, yradius):
    width, height = image.size
    dw = max(1, round(width * xradius * 2))
    dh = max(1, round(height * yradius * 2))
    light = ImageOps.invert(Image.radial_gradient("L")).resize((dw, dh), Image.Resampling.BILINEAR)
    mask = Image.new("L", image.size)
    mask.paste(light, (round(width * x - dw / 2), round(height * y - dh / 2)))
    return mask.point(lambda p: min(255, round(p * 1.47)))


def light_pool(s):
    """Keep the center of a mobile portrait legible while the room falls away."""
    x, y, w, h = _face(s)
    amount = _window(s.p, .22, .20)
    source = s.frame
    reduced = ImageEnhance.Brightness(source).enhance(1 - .67 * amount)
    reduced = Image.blend(reduced, reduced.filter(ImageFilter.GaussianBlur(3.5)), amount * .33)
    mask = _roundlight(source, x, y + .028, max(.44, w * 1.7), max(.33, h * 1.35))
    s.replace(Image.composite(source, reduced, mask))


def paper_trail(s):
    """Feed out a paper panel and disclose its lines progressively."""
    labels = s.labels[:5]
    reveal = ease(clamp(s.p / .77))
    x0, x1, top = .14, .86, .12
    y1 = top + (.29 + .069 * len(labels)) * reveal
    s.box((x0, top, x1, y1), "#FAF1DA", radius=3, outline="#BDAE91", width=2)
    s.line([(x0 - .04, top), (x1 + .04, top)], s.bg, width=9)
    if y1 > top + .09:
        s.text(s.title or "Bilješke", x0 + .05, top + .064, 33, "#28252C", family="serif", max_width=.59)
    if y1 > top + .14:
        s.line([(x0 + .05, top + .119), (x1 - .05, top + .119)], "#B4A38A", width=2)
    for index, label in enumerate(labels, start=1):
        y = top + .168 + (index - 1) * .060
        if y + .025 < y1:
            s.text(f"{index:02}", x0 + .048, y, 19, "#824239")
            s.text(label, x0 + .132, y, 24, "#28252C", max_width=.51)
    if s.subtitle and s.p > .85:
        s.text(s.subtitle, .5, y1 - .032, 19, "#5A5145", align="center", max_width=.56)
    notch = (x1 - x0) / 18
    points = [(x0 + i * notch, y1 - .008 * (i % 2)) for i in range(19)]
    s.line(points, "#C8B99A", width=2)


def _cool_grade(image):
    contrast = ImageEnhance.Contrast(image).enhance(.89)
    luminance = ImageOps.grayscale(contrast)
    wash = ImageOps.colorize(luminance, "#142032", "#E4BCA0", mid="#627986", midpoint=126)
    rated = Image.blend(ImageEnhance.Color(contrast).enhance(.73), wash, .42)
    return ImageEnhance.Brightness(rated).enhance(.88)


def night_glass(s):
    """Fade from the source into a matte, cool-shadow grade."""
    original = s.frame
    rated = _cool_grade(original)
    vignette = _roundlight(rated, .5, .49, .68, .70)
    rated = Image.composite(rated, ImageEnhance.Brightness(rated).enhance(.78), vignette)
    s.replace(Image.blend(original, rated, _window(s.p, .18, .17) * .88))


def comparison_rail(s):
    """Reveal alternate media with a draggable-looking split and guide markers."""
    original = s.frame
    alternate = ImageOps.fit(
        s.images[0].convert("RGB"), original.size, Image.Resampling.LANCZOS,
    ) if s.images else _cool_grade(original)
    x = lerp(.88, .12, ease(clamp((s.p - .12) / .69)))
    pixel = max(1, round(original.width * x))
    result = original.copy()
    result.paste(alternate.crop((pixel, 0, original.width, original.height)), (pixel, 0))
    s.replace(result)
    s.line([(x, .09), (x, .87)], "#F5ECDD", width=3)
    s.ellipse(_rect(x, .50, .084, .056), s.bg, outline=s.ink, width=3)
    s.line([(x - .019, .50), (x + .019, .50)], s.accent, width=3)
    if x > .22:
        s.box((.04, .12, .20, .167), s.bg, radius=5)
        s.text(s.labels[0] if s.labels else "Prije", .12, .145, 20, s.ink, align="center", max_width=.15)
    if x < .76:
        label = s.labels[1] if len(s.labels) > 1 else ("Poslije" if s.images else "Obrada")
        s.box((.79, .12, .96, .167), s.bg, radius=5)
        s.text(label, .875, .145, 20, s.ink, align="center", max_width=.16)


def margin_tasks(s):
    """Give the spoken steps a side panel with sequential checkmarks."""
    x, _, _, _ = _face(s)
    left = .53 if x < .50 else .045
    width = .42
    top = .19 - .11 * (1 - ease(clamp(s.p / .20)))
    labels = s.labels[:5] or ("Prvi korak", "Sljedeći korak")
    s.box((left, top, left + width, top + .12 + len(labels) * .074),
          s.bg, radius=14, outline=s.muted, width=2)
    s.text(s.title or "Zadaci", left + .037, top + .045, 30, s.ink, max_width=width - .071)
    for index, label in enumerate(labels):
        y = top + .108 + index * .074
        finished = s.p >= .27 + index * .61 / len(labels)
        color = s.accent if finished else s.muted
        s.box((left + .037, y - .012, left + .085, y + .019), color if finished else s.bg,
              radius=4, outline=color, width=2)
        if finished:
            s.line([(left + .047, y + .003), (left + .059, y + .011), (left + .076, y - .006)],
                   s.bg, width=3)
        s.text(label, left + .112, y + .003, 21, s.ink, max_width=width - .145)


def thought_tap(s):
    """Type a viewer prompt into a distinctly editorial card."""
    value = s.title or "Šta ti misliš?"
    reveal = clamp((s.p - .17) / .57)
    count = max(0, min(len(value), round(len(value) * reveal)))
    text = value[:count]
    if reveal < 1 and s.index % 14 < 8:
        text += "▏"
    y = lerp(.91, .73, ease(clamp(s.p / .27)))
    s.box((.10, y - .09, .90, y + .071), s.bg, radius=12, outline=s.accent, width=2)
    s.ellipse(_rect(.167, y - .025, .036, .036), s.secondary)
    s.text(s.subtitle or "KOMENTAR", .218, y - .057, 14, s.accent, max_width=.52)
    s.text(text, .218, y + .005, 25, s.ink, max_width=.59)
    if s.p > .79:
        pulse = 1 - .28 * (1 - ease(clamp((s.p - .79) / .13)))
        s.ellipse(_rect(.846, y - .025, .04 * pulse, .04 * pulse), s.accent)


def follow_flip(s):
    """Pop an original CTA chip through two states with a visible press."""
    entering = ease(clamp(s.p / .25))
    active = s.p >= .54
    button = s.accent if active else s.bg
    ink = s.bg if active else s.ink
    press = max(0, 1 - abs(s.p - .54) / .09)
    w = .63 - .068 * press
    h = .107 - .012 * press
    y = lerp(.88, .76, entering)
    s.box(_rect(.5, y, w, h), button, radius=13, outline=s.accent, width=3)
    labels = s.labels
    text = (labels[1] if len(labels) > 1 else "Pratiš") if active else (labels[0] if labels else "Zaprati")
    s.text(text, .51, y, 33, ink, align="center", max_width=.40)
    if active:
        s.line([(.71, y), (.727, y + .008), (.748, y - .012)], s.bg, width=4)
    else:
        s.line([(.719, y), (.747, y)], s.accent, width=4)
        s.line([(.733, y - .013), (.733, y + .013)], s.accent, width=4)
    if .39 < s.p < .60:
        ydot = y + lerp(.09, .00, ease(clamp((s.p - .39) / .15)))
        s.ellipse(_rect(.746, ydot, .038, .038), "#FAF1DA", outline=s.bg, width=2)


def freeze_marker(s):
    """Freeze the entry frame briefly and draw a tilted arrow toward the subject."""
    x, y, w, _ = _face(s)
    release = ease(clamp((s.p - .59) / .32))
    if release < 1:
        s.replace(Image.blend(s.pause_frame, s.frame, release))
    edge = -1 if x > .51 else 1
    target_x = clamp(x + edge * w * .58, .16, .84)
    origin_x = clamp(target_x + edge * .25, .08, .91)
    target_y = clamp(y - .035, .23, .73)
    origin_y = clamp(target_y + .18, .26, .79)
    reveal = ease(clamp((s.p - .06) / .25))
    if reveal:
        tip_x, tip_y = lerp(origin_x, target_x, reveal), lerp(origin_y, target_y, reveal)
        s.line([(origin_x, origin_y), (lerp(origin_x, tip_x, .53), lerp(origin_y, tip_y, .36)),
                (tip_x, tip_y)], s.accent, width=7)
        if reveal > .81:
            s.line([(tip_x + edge * .065, tip_y + .004), (tip_x, tip_y),
                    (tip_x + edge * .029, tip_y + .045)], s.accent, width=6)
    if s.title:
        s.text(s.title, .5, .16, 34, s.ink, align="center", max_width=.82)


PRESETS = {
    "noise": Preset(name="Editorial Stack", category="Media", draw=editorial_stack,
                    use="Shows several supporting clips or sources without replacing the speaker.",
                    needs=("up to five owned images",), timing="1.5–3.0 s on a line introducing a collection",
                    caveat="Unused source slots repeat the current frame. Supply distinct stills when examples matter.",
                    track=True, matte=True),
    "lineup": Preset(name="Story Index", category="Motion Graphics", draw=story_index,
                     use="Marks the sequence of a short list with countable steps before the explanation.",
                     needs=("optional step labels",), timing="1.8–3.0 s before a short list",
                     caveat="Short labels fit the stepped tile layout. Each tile aligns to a staggered reveal.",
                     track=True, matte=True),
    "locked-on": Preset(name="Subject Lock", category="Camera", draw=subject_lock,
                        use="Retrains the viewer’s eye on a moving speaker by steering the crop and the guide corners together.",
                        needs=("front-facing speaker",), timing="1.3–2.5 s at a change in speaker or perspective",
                        caveat="The guide sits at center in frames without a reliable detection.",
                        track=True),
    "orbit": Preset(name="Around the Point", category="Media", draw=around_the_point,
                     use="Introduces multiple related examples through a single circular movement with depth.",
                     needs=("three to five owned images",), timing="2.2–3.8 s with the motion starting before the payoff",
                     caveat="Representative stills stay more legible than dense screen captures.",
                     track=True, matte=True),
    "lean-in": Preset(name="Beat Punch", category="Camera", draw=beat_punch,
                       use="Places a short crop impulse on a word, punch line, or turn in the narration.",
                       needs=("timed cue",), timing="0.45–0.85 s starting just before the word",
                       caveat="Uses the detected speaking position when available and a centered crop otherwise.",
                       track=True),
    "backdrop-word": Preset(name="Word Stage", category="Typography", draw=word_stage,
                            use="Turns one consequential word into a large visual anchor behind the speaker.",
                            needs=("one short word or title",), timing="1.5–2.8 s as a section argument lands",
                            caveat="Keep the headline to a few words so there is room around the subject.",
                            track=True, matte=True),
    "spotlight": Preset(name="Light Pool", category="Lighting", draw=light_pool,
                         use="Releases visual competition from a bright or busy room while keeping context visible.",
                         needs=("visible speaker or centered subject",), timing="1.2–3.0 s on a point that needs sustained attention",
                         caveat="The center of the pool follows the face when the framing supplies one.",
                         track=True),
    "the-bill": Preset(name="Paper Trail", category="Motion Graphics", draw=paper_trail,
                        use="Turns instructions, quantities, or an itemized claim into a paper record viewers can follow.",
                        needs=("title and short supplied line items",), timing="2.5–4.5 s for three readable entries",
                        caveat="Use real item values when comparing costs. The panel only displays supplied entries."),
    "moody": Preset(name="Night Glass Grade", category="Color", draw=night_glass,
                     use="Adds a deliberate tonal change for a reflective segment or shift in atmosphere.",
                     timing="2.0–4.0 s at a chapter transition",
                     caveat="Check the source shadows if they already contain important details."),
    "swipe": Preset(name="Comparison Rail", category="Comparison", draw=comparison_rail,
                     use="Shows the same frame or position before and after a change so the viewer can inspect the difference.",
                     needs=("optional aligned comparison image",), timing="2.0–3.8 s with the result shown for the final beat",
                     caveat="With no alternate supplied the rail compares only color treatment."),
    "todo": Preset(name="Margin Tasks", category="Motion Graphics", draw=margin_tasks,
                    use="Keeps a checklist visible beside the speaker and marks each step as the explanation progresses.",
                    needs=("two to five step labels",), timing="2.6–4.2 s when naming separate steps",
                    caveat="The panel chooses the side opposite the active face when a position is available.",
                    track=True),
    "comment-box": Preset(name="Thought Tap", category="Social Cues", draw=thought_tap,
                          use="Reveals a prompted comment or question in the same rhythm as the call to respond.",
                          needs=("comment or prompt text",), timing="1.8–3.4 s near a question",
                          caveat="The display is an illustration of a comment, independent of posting."),
    "tap": Preset(name="Follow Flip", category="Social Cues", draw=follow_flip,
                   use="Makes the follow request visually clear as the lower-screen action animates through two states.",
                   needs=("optional before and after action labels",), timing="1.0–1.8 s near the CTA",
                   caveat="The animation represents a follow action locally on the exported image."),
    "pause-point": Preset(name="Freeze Marker", category="Camera", draw=freeze_marker,
                           use="Creates a short visual hold while a hand-drawn mark directs attention to the point of interest.",
                           needs=("reference frame from cue onset",), timing="0.7–1.3 s before a brief visual explanation",
                           caveat="The image freezes while narration continues, then dissolves back to the active frame.",
                           track=True),
}
