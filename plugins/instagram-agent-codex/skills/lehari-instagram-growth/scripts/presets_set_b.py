"""Original LeHari transitions, editorial scenes, and process graphics."""

from math import cos, pi, sin, tau

from PIL import Image, ImageFilter, ImageOps

from reel_preset_canvas import Preset, clamp, ease, lerp


PAPER = "#F4F0E8"
CHARCOAL = "#22252D"
RUST = "#BF452F"
LAVENDER = "#D8D1F4"
LIME = "#D9EE91"
CYAN = "#70D9EE"


def _blend(s, fill, amount):
    overlay = Image.new("RGB", s.frame.size, fill)
    s.replace(Image.blend(s.frame, overlay, clamp(amount)))


def _monochrome(s, dark, light, amount=1):
    graded = ImageOps.colorize(ImageOps.grayscale(s.frame), dark, light)
    s.replace(Image.blend(s.frame, graded, clamp(amount)))


def _moved(rect, dx=0, dy=0):
    x0, y0, x1, y1 = rect
    return x0 + dx, y0 + dy, x1 + dx, y1 + dy


def _soft_entry(s, span=.18):
    return ease(s.p / span)


def _title(s, fallback):
    return s.title or fallback


def _check(s, x, y, fill, back=False):
    s.line([(x - .012, y), (x - .004, y + .009), (x + .014, y - .011)],
           fill, 4, back=back)


def retire_bar(s):
    progress = ease(s.p)
    entrance = _soft_entry(s)
    signal = max(0, sin(s.seconds * 51)) * (1 - progress)
    shifted = s.frame.copy()
    stride = max(1, s.height // 30)
    for number in range(3):
        top = round((.35 + .19 * number + .11 * progress) * s.height)
        bottom = min(s.height, top + stride)
        shift = round(s.width * (.017 + number * .006) * signal)
        if shift > 0 and bottom > top:
            strip = s.frame.crop((shift, top, s.width, bottom))
            shifted.paste(strip, (0, top))
    s.replace(shifted)
    _blend(s, "#17213D", .20 * entrance)
    y = .69 + .12 * (1 - entrance)
    color = CYAN if progress < .86 else LIME
    s.box((.10, y - .060, .90, y + .071), "#161D30", radius=17)
    s.text(_title(s, "UKLANJANJE"), .14, y - .032, 25, color, max_width=.69)
    s.box((.14, y + .013, .86, y + .032), "#374461", radius=4)
    if progress > 0:
        s.box((.14, y + .013, .14 + .72 * progress, y + .032), color, radius=4)
    if progress > .86:
        _check(s, .84, y - .032, LIME)


def pocket_screen(s):
    active = _soft_entry(s, .24)
    original = s.frame
    soft = original.filter(ImageFilter.GaussianBlur(max(2, s.width // 20)))
    s.replace(Image.blend(original, soft, active))
    _blend(s, "#111B2B", .75 * active)
    factor = 1 - .32 * active
    left = (1 - factor) / 2
    top = .10 + .075 * active
    rect = (left, top, 1 - left, top + .76 * factor)
    s.box((rect[0] - .019, rect[1] - .012, rect[2] + .019, rect[3] + .061),
          "#EDE8DC", radius=24)
    s.paste(original, rect, radius=18)
    s.box((.43, top + .013, .57, top + .025), "#050A12", radius=7)
    s.line([(rect[0] + .03, rect[3] + .026), (rect[0] + .16, rect[3] + .026)], s.accent, 3)
    s.text(_title(s, "U KADRU"), .50, rect[3] + .032, 24, "#182138",
           align="center", max_width=.43)
    if s.subtitle:
        s.text(s.subtitle, .5, .855, 23, s.ink, align="center", max_width=.78)


def shortcut_stream(s):
    keys = s.labels or ("CMD", "K", "SHIFT", "TAB", "ALT", "ENTER")
    focus = s.face or (.5, .48, .24, .28)
    stacks = (.13, .78, .25, .65)
    for index in range(16):
        row, column = divmod(index, len(stacks))
        x = stacks[column] + .018 * sin(s.p * tau + index)
        y = (s.p * 1.12 + row * .26 + column * .13) % 1.04 - .03
        w = .15 if len(keys[index % len(keys)]) < 4 else .20
        if s.face is None and abs(x - focus[0]) < .26 and abs(y - focus[1]) < .27:
            continue
        background = "#202744" if index % 3 else "#344575"
        foreground = PAPER if index % 3 else CYAN
        s.box((x - w / 2, y - .027, x + w / 2, y + .024),
              background, radius=11, outline="#7280AF", width=2, back=True)
        s.text(keys[index % len(keys)], x, y - .002, 20, foreground,
               align="center", max_width=w * .89, back=True, family="mono")
    if s.title:
        s.text(s.title, .08, .12, 33, PAPER, max_width=.85, stroke=2)


def stop_mark(s):
    approach = .60 + .46 * ease(s.p / .18)
    pulse = .075 * sin(s.p * 27) * (1 - ease(s.p / .38))
    width = .72 * (approach + pulse)
    height = .112 * (approach + pulse)
    center_x = .50
    center_y = .67
    offset = .017 * (1 - _soft_entry(s, .21))
    rect = (center_x - width / 2, center_y - height / 2 - offset,
            center_x + width / 2, center_y + height / 2 - offset)
    s.box(_moved(rect, .010, .010), "#52262E", radius=9)
    s.box(rect, "#F8EAD6", outline=RUST, radius=9, width=7)
    x0, y0, x1, y1 = rect
    for x in (x0 + .036, x1 - .036):
        s.line([(x - .010, center_y - .006), (x + .010, center_y + .006)], RUST, 3)
        s.line([(x - .010, center_y + .006), (x + .010, center_y - .006)], RUST, 3)
    s.text(_title(s, "STOP"), center_x, center_y - offset, 54 * approach, "#8B2D29",
           align="center", max_width=width - .14, family="mono")
    for index in range(6):
        radius = .12 + .20 * ease(s.p / .31)
        angle = (index / 6 * tau) + .31
        if s.p < .31:
            x = center_x + cos(angle) * radius
            y = center_y + sin(angle) * radius * .45
            s.line([(x, y), (x + cos(angle) * .043, y + sin(angle) * .027)], RUST, 4)


def hinge_counter(s):
    phase = min(2, int(s.p * 3))
    stage = min(1, s.p * 3 - phase)
    flip = abs(cos(min(1, stage * 4) * pi))
    y = .125 + .018 * (1 - _soft_entry(s))
    halves = ((.31, y, .69, y + .070), (.31, y + .072, .69, y + .143))
    s.box(halves[0], "#27334D", radius=10)
    s.box(halves[1], "#11192D", radius=10)
    s.line([(.32, y + .072), (.68, y + .072)], "#7C8CA5", 2)
    s.text(str(3 - phase), .50, y + .071, 100 * max(.24, flip), PAPER,
           align="center", max_width=.31, family="mono")
    for x in (.32, .68):
        s.ellipse((x - .009, y + .066, x + .009, y + .078), s.accent)
    s.box((.31, y + .165, .69, y + .171), "#55617C")
    s.box((.31, y + .165, .31 + .38 * s.p, y + .171), s.accent)
    if s.title:
        s.text(s.title, .50, y + .195, 24, s.ink,
               align="center", max_width=.70, stroke=2)


def frame_tunnel(s):
    seed = s.frame
    center = s.face or (.50, .47, .23, .29)
    cx = clamp(center[0], .36, .65)
    cy = clamp(center[1], .31, .65)
    travel = s.p ** .7
    scale = 1.0 + .85 * travel
    base = s.crop(scale, cx, cy, image=seed)
    darkness = Image.new("RGB", base.size, "#15263B")
    s.replace(Image.blend(base, darkness, .52 * _soft_entry(s)))
    for index in range(5):
        w = (.82 - index * .136) * (1 + .07 * travel)
        h = (.79 - index * .145) * (1 + .07 * travel)
        offset = .042 * sin(index * .58 + s.p * pi)
        rect = (cx - w / 2 + offset, cy - h / 2, cx + w / 2 + offset, cy + h / 2)
        sample = s.crop(1 + index * .12 + travel * .11, cx, cy, image=seed)
        s.paste(sample, rect, opacity=1 - index * .095, radius=12, back=True,
                border=s.secondary if index % 2 else s.accent)
    if s.title:
        s.text(s.title, .5, .83, 44, s.ink, align="center", max_width=.84, stroke=3)


def periodical_cover(s):
    entrance = _soft_entry(s, .23)
    original = s.frame
    matte = Image.new("RGB", original.size, PAPER)
    s.replace(Image.blend(original, matte, .93 * entrance))
    inset = .025 + .045 * entrance
    s.paste(original, (inset, .19, 1 - inset, .76), fit="cover",
            opacity=entrance, border="#526057")
    s.box((.025, .04, .975, .94), (0, 0, 0, 0), outline="#61736A", width=2)
    s.line([(.071, .105), (.93, .105)], "#526057", 2)
    s.text(_title(s, "U PRVOM PLANU"), .5, .145, 61, "#1E385E",
           align="center", family="serif", max_width=.86)
    s.box((.07, .73, .93, .82), "#1E385E")
    if s.subtitle:
        s.text(s.subtitle, .5, .777, 27, PAPER, align="center", max_width=.77)
    for index, label in enumerate(s.labels[:2]):
        x = .07 if index == 0 else .93
        s.text(label, x, .87, 21, "#1E385E", align="left" if index == 0 else "right",
               max_width=.40, family="mono")


def ink_trace(s):
    target = s.face or (.58, .47, .23, .24)
    right = target[0] < .55
    direction = 1 if right else -1
    start_x = .21 if right else .81
    end_x = clamp(target[0] + direction * .13, .16, .84)
    start_y = clamp(target[1] + .26, .46, .80)
    end_y = clamp(target[1] + .09, .27, .70)
    vertices = []
    for number in range(28):
        t = number / 27
        x = lerp(start_x, end_x, t) + direction * .135 * sin(pi * t)
        y = lerp(start_y, end_y, t) + .050 * sin(pi * 2 * t)
        vertices.append((x, y))
    progress = min(len(vertices), 2 + round(ease(s.p / .57) * len(vertices)))
    ink = s.accent
    s.line(vertices[:progress], ink, 8)
    if progress == len(vertices):
        x, y = vertices[-1]
        s.line([(x - direction * .021, y + .037), (x, y), (x + direction * .044, y + .024)],
               ink, 7)
        s.ellipse((start_x - .017, start_y - .011, start_x + .017, start_y + .011),
                  (0, 0, 0, 0), outline=ink, width=4)
    if s.title:
        s.text(s.title, .09, .85, 35, s.ink, max_width=.81, stroke=3)


def float_board(s):
    source = s.frame
    positions = (
        [(.07, .20, .41, .33), (.56, .46, .91, .59), (.13, .72, .67, .81)]
        if s.matte is not None
        else [(.07, .12, .46, .25), (.55, .17, .93, .30), (.64, .37, .96, .50)]
    )
    labels = s.labels or tuple(item for item in (s.title, s.subtitle) if item) or ("DETALJ", "PRIMJER")
    for index, rect in enumerate(positions[: len(labels)]):
        local = ease((s.p - index * .10) / .24)
        if local == 0:
            continue
        y = .09 * (1 - local) + .011 * sin(s.p * tau + index)
        x0, y0, x1, y1 = moved = _moved(rect, dy=y)
        patch = source.crop((round(x0 * s.width), round(y0 * s.height),
                             round(x1 * s.width), round(y1 * s.height)))
        patch = patch.filter(ImageFilter.GaussianBlur(max(5, s.width // 32)))
        s.paste(patch, moved, radius=16, opacity=.83, back=True)
        s.box(moved, (19, 36, 56, 154), radius=16, outline="#A9DCEF", width=2, back=True)
        s.line([(x0 + .017, y0 + .017), (x0 + .091, y0 + .017)], CYAN, 3, back=True)
        if index < len(s.images):
            s.paste(s.images[index], (x0 + .014, y0 + .030, x0 + .107, y1 - .017),
                    radius=7, back=True)
        x = x0 + (.117 if index < len(s.images) else .024)
        s.text(labels[index], x, y0 + (y1 - y0) * .61, 25, PAPER,
               max_width=x1 - x - .016, back=True)


def vermilion_print(s):
    snap = _soft_entry(s, .11)
    _monochrome(s, "#1B1E23", "#FAF1DE", snap)
    title = _title(s, "REZ")
    s.box((.07, .185, .93, .36), "#BF452F", back=True)
    s.text(title, .50, .275 + .03 * (1 - snap), 125, "#F9EDDA",
           align="center", max_width=.82, back=True)
    notes = s.labels[:3] or ((s.subtitle,) if s.subtitle else ())
    if notes:
        for index, note in enumerate(notes):
            arrival = ease((s.p - .18 - index * .14) / .14)
            if not arrival:
                continue
            left = .10 + .37 * (1 - arrival)
            right = .90
            y = .66 + index * .052
            s.box((left, y, right, y + .045), "#F2EDD9" if index != 1 else RUST)
            s.text(note, left + .025, y + .023, 25, CHARCOAL if index != 1 else PAPER,
                   max_width=right - left - .048)


def over_under_title(s):
    progress = _soft_entry(s, .25)
    base = s.frame
    seam = .49 * progress
    crop_height = max(1, round(s.height * (1 - seam)))
    if s.face:
        _, face_y, _, _ = s.face
        crop_top = round(clamp(face_y * s.height - crop_height * .43, 0, s.height - crop_height))
    else:
        crop_top = (s.height - crop_height) // 2
    portrait = base.crop((0, crop_top, s.width, crop_top + crop_height))
    s.paste(portrait, (0, seam, 1, 1), fit="stretch")
    s.box((0, 0, 1, seam), "#213C58")
    if s.images and progress > .50:
        s.paste(s.images[0], (.65, seam * .12, .95, seam * .79),
                fit="cover", radius=13, border="#BACAE5")
    maximum_width = .53 if s.images else .82
    center = .09 + maximum_width / 2
    s.box((.09, .09 * progress, .24, .105 * progress), CYAN)
    s.text(_title(s, "DETALJ"), center, seam * .52, 65 * max(.25, progress), PAPER,
           align="center", family="serif", max_width=maximum_width)
    if s.subtitle:
        s.text(s.subtitle, center, seam * .75, 25 * max(.35, progress),
               "#C8D8ED", align="center", max_width=maximum_width)
    s.line([(0, seam), (1, seam)], CYAN, 3)


def lilac_follow_card(s):
    transition = _soft_entry(s, .20)
    _blend(s, LAVENDER, .29 * transition)
    s.box((.055, .135, .94, .37), "#D8D1F4", radius=23, back=True)
    s.text(_title(s, "PRATI"), .50, .257 + .02 * (1 - transition),
           105, "#43376C", align="center", max_width=.85, back=True, family="serif")
    y = .77 + .09 * (1 - transition)
    s.box((.10, y - .061, .90, y + .059), "#FAF4E7", radius=24)
    avatar = s.photo(0)
    s.paste(avatar, (.131, y - .033, .236, y + .032), fit="cover", radius=40)
    label = s.labels[0] if s.labels else s.subtitle
    if label:
        s.text(label, .258, y, 23, "#282238", max_width=.28)
    checked = s.p > .56
    s.box((.585, y - .025, .86, y + .025), "#DAD2E8" if checked else "#493B67",
          radius=15)
    state_x = .72 if not checked else .74
    if checked:
        _check(s, .62, y, "#43376C")
    s.text("PRATIŠ" if checked else "ZAPRATI", state_x, y, 20,
           "#43376C" if checked else PAPER, align="center", max_width=.19)


def blueprint_checks(s):
    entry = _soft_entry(s)
    _blend(s, "#c8d9e9", .28 * entry)
    s.box((0, 0, 1, 1), "#DDEBF2", back=True)
    for step in range(1, 11):
        pos = step / 11
        s.line([(pos, 0), (pos, 1)], "#9ABACD", 2 if step % 3 == 0 else 1, back=True)
        s.line([(0, pos), (1, pos)], "#9ABACD", 2 if step % 3 == 0 else 1, back=True)
    for i, x in enumerate((.21, .76)):
        y = .21 + .045 * i + .06 * (1 - ease((s.p - .08 * i) / .21))
        s.box((x - .124, y - .100, x + .124, y + .110), PAPER,
              radius=11, outline="#557E9F", back=True)
        s.paste(s.photo(i), (x - .108, y - .085, x + .108, y + .072),
                radius=8, back=True)
        s.line([(x - .080, y + .087), (x + .080, y + .087)], "#456682", 2, back=True)
    labels = s.labels[:3] or tuple(item for item in (s.title, s.subtitle) if item) or ("PREGLED", "PROVJERA")
    ready = int(s.p * (len(labels) + 1))
    for i, text in enumerate(labels):
        y = .66 + .062 * i
        checked = ready > i
        s.box((.12, y, .88, y + .05), "#234368" if checked else "#F0F5F8",
              radius=24, outline="#5087AF", width=2)
        s.ellipse((.153, y + .012, .191, y + .037),
                  "#69B8DE" if checked else "#8DACC4")
        if checked:
            _check(s, .172, y + .024, "#182A42")
        s.text(text, .213, y + .025, 23, PAPER if checked else "#22384C",
               max_width=.60)


def red_edit_desk(s):
    step = _soft_entry(s)
    _monochrome(s, "#201D31", "#F7DDD3", .83 * step)
    s.box((.07, .62, .93, .88), "#211E31", radius=14)
    s.line([(.09, .663), (.91, .663)], "#5F496B", 2)
    s.text(_title(s, "TOK MONTAŽE"), .11, .644, 25, "#FFEAD9", max_width=.71)
    roles = s.labels[:3] or ("KADAR", "ZVUK", "TITL")
    tracks = (
        ((.33, .49), (.51, .65), (.68, .83)),
        ((.33, .58), (.59, .87)),
        ((.37, .46), (.53, .62), (.70, .86)),
    )
    for index, label in enumerate(roles):
        y = .690 + .048 * index
        s.text(label, .11, y + .014, 17, "#E9CBE3", max_width=.18, family="mono")
        s.line([(.31, y + .033), (.89, y + .033)], "#604B6D", 1)
        for left, right in tracks[index]:
            fill = ("#BE5A5B", "#6C7696", "#A67D50")[index]
            s.box((left, y, right, y + .024), fill, radius=6)
    cursor = lerp(.32, .87, ease(s.p))
    s.line([(cursor, .666), (cursor, .852)], "#FFB365", 4)
    s.ellipse((cursor - .013, .838, cursor + .013, .853), "#F6A45D")
    for index in range(5):
        x = .32 + index * .137
        s.line([(x, .855), (x, .863)], "#A38EAF", 2)


PRESETS = {
    "uninstall": Preset(
        name="Signal za uklanjanje", category="prijelaz", draw=retire_bar,
        use="Da završetak odbačene ideje djeluje namjerno, uz animiranu traku i kratke pomake slike.",
        timing="0,7–1,6 s na riječi koja prekida temu.",
        caveat="Koristi kratko. Pomaci hvataju pažnju i mogu otežati čitanje titla.",
    ),
    "reel-frame": Preset(
        name="Džepni ekran", category="okvir", draw=pocket_screen,
        use="Odvaja demonstraciju ili citirani kadar tako što živi snimak uvodi u manji urednički ekran.",
        timing="1,5–3 s za prikaz snimka unutar snimka.",
        caveat="Sitan tekst u izvoru ostaje sitan. Za dokaz prvo izreži relevantan detalj.",
    ),
    "shortcut-rain": Preset(
        name="Tok tipki", category="pozadina", draw=shortcut_stream,
        use="Pokazuje rad s tastaturom ili niz prečica kroz nekoliko pokretnih kolona tipki.",
        needs=("labels",), timing="1,5–3 s uz demonstraciju prečice.",
        caveat="Zadaj konkretne tipke. Bez oznaka izlaze opšti primjeri.",
        track=True, matte=True,
    ),
    "reject-stamp": Preset(
        name="Crveni veto", category="reakcija", draw=stop_mark,
        use="Daje jasnu vizuelnu reakciju na pogrešan izbor ili obrazac koji treba zaustaviti.",
        needs=("title",), timing="0,5–1,1 s na riječi ne, stop ili pogrešno.",
        caveat="Zadrži znak kratko da sadržaj ostane u prvom planu.",
    ),
    "countdown-flip": Preset(
        name="Mehaničko odbrojavanje", category="otkrivanje", draw=hinge_counter,
        use="Stvara iščekivanje prije rezultata, uz tri diskretna mehanička preklopa cifara.",
        timing="3 s neposredno prije otkrivanja.",
        caveat="Brojevi su tri faze efekta. Trajanje 3 s daje približno sekundu po broju.",
    ),
    "rabbit-hole": Preset(
        name="Tunel kadrova", category="dubina", draw=frame_tunnel,
        use="Naglašava ulazak dublje u temu slojevima istog kadra i postepenim približavanjem.",
        timing="1,3–2,4 s na početku dubljeg objašnjenja.",
        caveat="Kod govornog kadra prati lice. Bez sigurnog praćenja koristi sredinu kadra.",
        track=True, matte=True,
    ),
    "cover-star": Preset(
        name="Urednička naslovnica", category="okvir", draw=periodical_cover,
        use="Pretvara portret ili gotov rad u naslovnicu s velikim uredničkim naslovom i potpisom.",
        needs=("title", "subtitle"), timing="1,8–3 s na predstavljanju osobe ili rezultata.",
        caveat="Naslov i potpis uzmi iz videa. Predložak koristi vlastiti izgled časopisa.",
    ),
    "scribble": Preset(
        name="Rukom povučena strelica", category="oznaka", draw=ink_trace,
        use="Vodi pogled prema osobi ili mjestu koje je teško primijetiti na prvom gledanju.",
        timing="0,8–1,7 s kad se u govoru spomene detalj.",
        caveat="Prati položaj lica kad ga nađe. Za drugi detalj postavi efekat u njegovu regiju.",
        track=True,
    ),
    "glass-widgets": Preset(
        name="Lebdeće staklene bilješke", category="pozadina", draw=float_board,
        use="Uvodi kratke pojmove ili vizuelne reference na staklenim karticama u nekoliko koraka.",
        needs=("labels",), timing="2–4 s za najviše tri kratka pojma.",
        caveat="Kartice dobro rade na mirnijem kadru. Snimci i sličice su opcioni.",
        track=True, matte=True,
    ),
    "red-collage": Preset(
        name="Cinober kolaž", category="naglasak", draw=vermilion_print,
        use="Ističe ključnu riječ kontrasnim portretom i izbacuje do tri kratke fraze u ritmu govora.",
        needs=("title", "labels"), timing="1,6–3 s za glavnu riječ i kratke potpore.",
        caveat="Da se linije stignu pročitati, koristi dvije ili tri riječi po frazi.",
        track=True, matte=True,
    ),
    "split-headline": Preset(
        name="Naslov iznad kadra", category="raspored", draw=over_under_title,
        use="Otvara gornji panel za tezu ili dokaz, a govornika pomjera u donji dio efekta.",
        needs=("title",), timing="1,5–3 s za uvod u sljedeći korak.",
        caveat="Gornji panel može dobiti sliku. Donji izrez prati visinu lica kad ga prepozna.",
        track=True,
    ),
    "pastel-word": Preset(
        name="Lavanda i praćenje", category="interakcija", draw=lilac_follow_card,
        use="Vizualizuje prelaz iz poziva na praćenje u potvrđeno stanje na originalnoj kartici.",
        needs=("title", "subtitle"), timing="1,6–2,8 s kad se spomene mjera ili uzvratna radnja.",
        caveat="Oznaka praćenja je animirana ilustracija u videu. Profil i fotografija su opcioni.",
        track=True, matte=True,
    ),
    "check-pills": Preset(
        name="Nacrt sa provjerama", category="proces", draw=blueprint_checks,
        use="Pretvara nekoliko kratkih kriterijuma u provjere uz dvije uokvirene vizuelne reference.",
        needs=("labels",), timing="2–4 s preko demonstracije ili poređenja.",
        caveat="Najbolje rade do tri kriterijuma. Bez slika koristi trenutni kadar kao referencu.",
        track=True, matte=True,
    ),
    "timeline": Preset(
        name="Crveni montažni sto", category="proces", draw=red_edit_desk,
        use="Prikazuje strukturu objašnjenja ili montaže kroz tri trake i animiranu poziciju reprodukcije.",
        timing="2–4 s uz izgovoreni opis procesa.",
        caveat="Trake služe kao grafička ilustracija. Za stvarne nazive koristi labels.",
    ),
}
