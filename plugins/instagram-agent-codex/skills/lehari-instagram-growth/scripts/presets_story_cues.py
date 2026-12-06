"""Animated phone, message, and follow cues for narrated stories."""

from math import pi, sin

from PIL import ImageDraw

from presets_studio import INK, PAPER, PEACH, PLUM, RUST, face_top, glass_card, rgba
from reel_preset_canvas import Preset, clamp, ease, lerp


GREEN = "#50654F"


def cue_motion(scene):
    # Preserve the hit timings in ordinary cues and compress them in shorter edits.
    elapsed = scene.seconds / clamp(scene.duration / 1.45, .1, 1)
    fade_window = min(.24, scene.duration * .25)
    arriving = ease(elapsed / .18)
    leaving = ease((scene.seconds - scene.duration + fade_window) / fade_window)
    opacity = arriving * (1 - leaving)
    y = clamp(face_top(scene) - .14, .09, .128) + .018 * (1 - arriving) - .013 * leaving
    return elapsed, opacity, y


def pulse(elapsed, center, half_width):
    return ease(1 - abs(elapsed - center) / half_width)


def circle(scene, x, y, radius, fill=None, outline=None, width=2):
    vertical = radius * scene.width / scene.height
    scene.ellipse((x - radius, y - vertical, x + radius, y + vertical), fill, outline, width)


def cue_title(scene, x, y, opacity):
    title = scene.title.upper()
    width = clamp(.042 + .018 * len(title), .133, .56)
    height = min(.0105, .019 * scene.width / scene.height)
    scene.box((x, y - height, x + width, y + height), rgba(PLUM, .82 * opacity), radius=4)
    scene.text(title, x + .012, y, 15, rgba(PAPER, opacity), family="mono", weight="regular",
               max_width=width - .027)


def message_typing(scene):
    time, opacity, top = cue_motion(scene)
    if opacity <= 0:
        return
    messages = [label for label in scene.labels[:2] if label.strip()]
    if not messages and scene.subtitle.strip():
        messages = [scene.subtitle]

    left = .11
    height = min(.047, .089 * scene.width / scene.height)
    if scene.title:
        cue_title(scene, left, top - .024, opacity)

    first = messages[0] if messages else ""
    writing = ease((time - .62) / .33) if first else 0
    expansion = ease((time - .55) / .32) if first else 0
    width = lerp(.18, clamp(.26 + len(first) * .012, .35, .70), expansion)
    glass_card(scene, (left, top, left + width, top + height), opacity, warm=True)
    center_y = top + height * .5
    dot_opacity = opacity * (1 - ease((time - .56) / .10)) if first else opacity
    if dot_opacity > 0:
        repeat = time if first else .16 + (max(0, time - .16) % .49)
        for index, center in enumerate((.20, .33, .46)):
            beat = pulse(repeat, center, .13)
            circle(scene, left + .051 + .033 * index, center_y - .005 * beat,
                   .0075 + .0025 * beat, rgba(RUST, dot_opacity * (.52 + .46 * beat)))
    if first and writing > 0:
        visible = max(1, round(len(first) * writing))
        scene.text(first[:visible], left + .029, center_y, 24, rgba(INK, opacity), weight="semibold",
                   max_width=width - .055)

    if len(messages) == 2:
        arrival = ease((time - .86) / .29)
        second = messages[1]
        if arrival <= 0:
            return
        x = .173 + .045 * (1 - arrival)
        y = top + height + .009 + .009 * (1 - arrival)
        width = clamp(.26 + len(second) * .012, .35, .68)
        glass_card(scene, (x, y, x + width, y + height), opacity * arrival, warm=False)
        scene.text(second, x + .029, y + height * .50, 24, rgba(INK, opacity * arrival), weight="semibold",
                   max_width=width - .055)


def phone_alert(scene):
    time, opacity, top = cue_motion(scene)
    if opacity <= 0:
        return
    beats = (.14, .48, .82)
    ringing = max(pulse(time, when, .15) for when in beats)
    left = .112 + .016 * ringing * sin(2 * pi * 12 * time)
    title = scene.title.strip() or "Dolazni poziv"
    subtitle = scene.subtitle.strip()
    width = clamp(.34 + max(len(title), len(subtitle)) * .012, .49, .75)
    height = min(.083, .149 * scene.width / scene.height)
    glass_card(scene, (left, top, left + width, top + height), opacity, warm=False)

    icon_x, icon_y = left + .078, top + height * .5
    for when in beats:
        time_from_hit = time - when
        if 0 <= time_from_hit <= .28:
            wave = time_from_hit / .28
            circle(scene, icon_x, icon_y, .034 + .021 * wave, outline=rgba(RUST, opacity * (1 - wave)), width=2)
    circle(scene, icon_x, icon_y, .030, rgba(RUST, opacity))
    vertical = scene.width / scene.height
    receiver = ((-.011, -.010), (-.012, -.006), (-.008, .003),
                (.003, .011), (.011, .012), (.014, .008))
    scene.line(tuple((icon_x + dx, icon_y + dy * vertical) for dx, dy in receiver), rgba(PAPER, opacity), 3.5)
    scene.text(title, left + .143, top + height * (.40 if subtitle else .50), 26,
               rgba(INK, opacity), weight="bold", max_width=width - .169)
    scene.text(subtitle, left + .143, top + height * .71, 17, rgba(INK, opacity * .74), weight="regular",
               max_width=width - .169)


def click_pointer(scene, x, y, opacity):
    shape = ((0, 0), (.013, .044), (.021, .027), (.034, .034), (.039, .026),
             (.027, .019), (.043, .014))
    vertical = scene.width / scene.height
    points = [scene.xy(x + dx, y + dy * vertical) for dx, dy in shape]
    ImageDraw.Draw(scene.canvas()).polygon(points, fill=rgba(PAPER, opacity), outline=rgba(PLUM, opacity),
                                          width=scene.pixels(2, 1))


def follow_click(scene):
    time, opacity, top = cue_motion(scene)
    if opacity <= 0:
        return
    before = scene.labels[0].strip() if scene.labels else "Zaprati"
    after = scene.labels[1].strip() if len(scene.labels) > 1 else "Pratiš"
    reverse = after.casefold() in {"zaprati", "follow", "subscribe"}
    start_color, end_color = (GREEN, RUST) if reverse else (RUST, GREEN)
    if scene.title:
        cue_title(scene, .11, top - .024, opacity)

    click = pulse(time, .50, .10)
    transition = ease((time - .50) / .18)
    width = clamp(.245 + max(len(before), len(after)) * .012, .32, .70)
    height = min(.061, .11 * scene.width / scene.height)
    shrink = .010 * click
    x0, x1 = .11 + shrink, .11 + width - shrink
    y0, y1 = top + shrink * .48, top + height - shrink * .48
    center_x, center_y = (x0 + x1) / 2, (y0 + y1) / 2
    start_rgb, end_rgb = rgba(start_color, opacity), rgba(end_color, opacity)
    fill = tuple(round(lerp(start, end, transition)) for start, end in zip(start_rgb, end_rgb))
    scene.box((x0 + .004, y0 + .003, x1 + .004, y1 + .003), rgba(PLUM, opacity * .31), radius=13)
    scene.box((x0, y0, x1, y1), fill, radius=13, outline=rgba(PEACH, opacity * .48), width=1.5)
    if transition < .5:
        scene.text(before, center_x, center_y - .012 * transition, 29, rgba(PAPER, opacity * (1 - 2 * transition)),
                   align="center", weight="bold", max_width=width - .082)
    else:
        scene.text(after, center_x, center_y + .012 * (1 - transition), 29, rgba(PAPER, opacity * (2 * transition - 1)),
                   align="center", weight="bold", max_width=width - .082)

    if .50 <= time < .89:
        wave = (time - .50) / .39
        circle(scene, x1 - .042, y1 - .012, .015 + .050 * wave,
               outline=rgba(PEACH, opacity * (1 - wave)), width=3)
    pointer_alpha = opacity * ease((time - .15) / .21) * (1 - ease((time - .76) / .21))
    if pointer_alpha > 0:
        approach = 1 - ease((time - .14) / .36)
        click_pointer(scene, x1 - .043 + .065 * approach, y1 - .012 + .026 * approach, pointer_alpha)


PRESETS = {
    "message-typing": Preset(
        "message-typing", "story", message_typing, "Show typing dots and reveal one or two recreated message bubbles.",
        needs=("labels",), timing="1.5–2.4 s", caveat="Use short text, with an optional title identifying a reconstruction.",
        track=True,
    ),
    "phone-alert": Preset(
        "phone-alert", "story", phone_alert, "Signal an incoming call with a vibrating card and animated rings.",
        timing="1.4–2.2 s", caveat="Use title and subtitle to customize the call card.", track=True,
    ),
    "follow-click": Preset(
        "follow-click", "story", follow_click, "Animate the action and resulting state of a follow button.",
        timing="1.3–2.1 s", caveat="Use two labels for a custom before and after state.", track=True,
    ),
}
