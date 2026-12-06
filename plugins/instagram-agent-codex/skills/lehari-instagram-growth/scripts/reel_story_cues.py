"""Suggest editable Reel cues from phrases in a word-timestamped transcript."""

from collections import defaultdict, deque


FOLLOW_BCS = ("zapratio", "zapratila", "zapratili")
UNFOLLOW_BCS = ("otpratio", "otpratila", "otpratili")

PHRASES = (
    ("message", "bcs", (
        "javi mi se lik", "javi mi se covjek", "javi mi se coek", "javi mi se porukom",
        "javlja mi se", "javio mi se", "javila mi se", "javili mi se",
        "mi se javio", "mi se javila", "mi se javlja", "mi se javili",
        "poslao mi poruku", "poslao mi je poruku", "posalje mi poruku", "posalje mi duzu poruku",
        "poslala mi poruku", "poslala mi je poruku", "salje mi poruku", "salje mi duzu poruku",
        "stigla mi je poruka", "stize mi poruka",
    )),
    ("message", "en", (
        "messaged me", "texted me", "dmed me", "dm d me", "sent me a dm",
        "sent me a message", "sent me a text", "sent me another message",
        "i got a message", "i got a text", "i received a message",
    )),
    ("phone", "bcs", (
        "nazvao me", "nazvala me", "nazvali me", "me nazvao", "me nazvala", "me nazvali",
        "me je nazvao", "me je nazvala", "nazvao me je", "nazvala me je",
        "nazvao sam ga", "nazvala sam ga", "nazvao sam je", "nazvala sam je",
        "zvao me", "zvala me", "zvali me", "zove me", "me zvao", "me zvala", "me zove",
        "javi mi se telefonom", "javio mi se telefonom", "javila mi se telefonom", "javlja mi se telefonom",
        "pozvao me telefonom", "pozvala me telefonom", "pozvao me na telefon", "pozvala me na telefon",
        "poziv na telefon", "telefonski poziv", "zvoni mi telefon", "telefon mi zvoni",
        "zazvoni mi telefon", "zazvonio mi je telefon", "zazvoni telefon", "zazvonio telefon",
    )),
    ("phone", "en", (
        "called me", "phoned me", "i called him", "i called her", "i called them",
        "i phoned him", "i phoned her", "got a phone call", "received a phone call",
        "my phone rang", "my phone started ringing", "my phone was ringing",
        "video called me", "facetimed me",
    )),
    ("follow", "bcs", (
        *(f"{verb} me" for verb in FOLLOW_BCS), *(f"me {verb}" for verb in FOLLOW_BCS),
        *(f"me je {verb}" for verb in FOLLOW_BCS),
        "zaprati me lik", "zaprati me covjek", "zaprati me coek",
        "zapratio sam ga", "zapratio sam je", "zapratila sam ga", "zapratila sam je",
    )),
    ("follow", "en", (
        "followed me", "started following me", "i followed him", "i followed her", "i followed them",
    )),
    ("unfollow", "bcs", (
        *(f"{verb} me" for verb in UNFOLLOW_BCS), *(f"me {verb}" for verb in UNFOLLOW_BCS),
        *(f"me je {verb}" for verb in UNFOLLOW_BCS),
        "otpratio sam ga", "otpratio sam je", "otpratila sam ga", "otpratila sam je",
        "otprati me covjek", "otprati me coek", "otprati me lik",
    )),
    ("unfollow", "en", (
        "unfollowed me", "stopped following me", "i unfollowed him", "i unfollowed her", "i unfollowed them",
    )),
)

GUARDS = {
    "bcs": {
        "ne", "nije", "nisam", "nisi", "nismo", "niste", "nisu", "nemoj", "nema",
        "nijesam", "nijesi", "nijesmo", "nijeste", "nijesu",
        "nikad", "nikada", "ako", "ukoliko", "mozda", "valjda", "zamisli", "zamislite",
    },
    "en": {
        "not", "never", "didnt", "doesnt", "dont", "didn", "doesn", "don", "isn", "wasn",
        "if", "unless", "whether", "would", "could", "might", "maybe", "imagine", "pretend",
    },
}
CLAUSE_BREAKS = {"bcs": {"ali", "medjutim", "međutim", "nego"}, "en": {"but", "however"}}
CALL_DESCRIPTORS = {"a", "an", "the", "by", "names", "out", "stupid", "crazy", "rude", "wrong"}
CALL_TIME_WORDS = {"day", "few", "couple", "minute", "second", "hour", "week", "month", "year", "time"}
BCS_NONCONTACT = {"bol", "problem", "greska", "simptom", "glavobolja", "mucnina", "misao", "ideja"}
PHYSICAL_FOLLOW = {"home", "into", "outside", "around", "inside", "through", "down", "to"}
EVENT_SPACING = {"message": 4.8, "phone": 5.5, "follow": 4.0, "unfollow": 4.0}
CUES_PER_MINUTE = {"minimal": 4, "balanced": 8, "bold": 12}

PATTERNS = defaultdict(list)
for kind, language, phrases in PHRASES:
    for phrase in phrases:
        parts = tuple(phrase.split())
        PATTERNS[parts[0]].append((parts, kind, language))
for matches in PATTERNS.values():
    matches.sort(key=lambda match: len(match[0]), reverse=True)


def nearby_context(words, start, end, language):
    """Limit a guard to a few neighboring words with no audible pause."""
    before, after = [], []
    boundary = words[start][1]
    for token, time in reversed(words[max(0, start - 5):start]):
        if boundary - time > .68 or words[start][1] - time > 1.4 or token in CLAUSE_BREAKS[language]:
            break
        before.append(token)
        boundary = time
    boundary = words[end - 1][1]
    for token, time in words[end:end + 3]:
        if time - boundary > .68 or time - words[end - 1][1] > 1.2 or token in CLAUSE_BREAKS[language]:
            break
        after.append(token)
        boundary = time
    return tuple(reversed(before)), tuple(after)


def event_matches(words, start, parts, kind, language):
    end = start + len(parts)
    excerpt = words[start:end]
    if tuple(token for token, _ in excerpt) != parts:
        return False
    if excerpt[-1][1] - excerpt[0][1] > 2.6 or any(
        right[1] - left[1] > .86 for left, right in zip(excerpt, excerpt[1:])
    ):
        return False
    before, after = nearby_context(words, start, end, language)
    if GUARDS[language].intersection(before):
        return False
    if language == "bcs" and any(pair == ("da", "li") for pair in zip(before, before[1:])):
        return False
    if kind == "message" and language == "bcs" and after and after[0] in BCS_NONCONTACT:
        return False
    if kind == "phone" and after:
        if language == "en" and ("called" in parts or "phoned" in parts) and after[0] in CALL_DESCRIPTORS:
            if after[0] not in {"a", "an", "the"} or not CALL_TIME_WORDS.intersection(after[1:]):
                return False
        if language == "bcs" and any(token in parts for token in ("zvao", "zvala", "zvali", "zove")):
            if after[0] in {"na", "u", "kod"} and not {"telefon", "telefonom", "viber", "whatsapp"}.intersection(after):
                return False
    if kind == "follow" and language == "en" and after and after[0] in PHYSICAL_FOLLOW:
        return False
    return True


def make_cue(kind, language, anchor, length):
    is_bcs = language == "bcs"
    if kind == "message":
        effect, lead, run = "message-typing", .16, 2.35
        content = {"labels": ["Stigla je poruka" if is_bcs else "New message"]}
        sounds = [("notification", .2, -12, None), ("keyboard", .33, -14, .62)]
    elif kind == "phone":
        effect, lead, run = "phone-alert", .14, 1.9
        content = {"title": "Dolazni poziv" if is_bcs else "Incoming call"}
        sounds = [("phone-ring", .14, -15, .95)]
    else:
        effect, lead, run = "follow-click", .41, 1.55
        states = ["Zaprati", "Pratiš"] if is_bcs else ["Follow", "Following"]
        content = {"labels": states if kind == "follow" else states[::-1]}
        sounds = [("click", .50, -11, None)] if kind == "follow" else [("crack", .50, -15, None)]
    start = round(max(0, anchor - lead), 3)
    end = min(length, round(start + run, 3))
    if end - start < 1.02:
        return None
    effects = []
    for sound, offset, gain, duration in sounds:
        layer = {"sound": sound, "offset": offset, "gain_db": gain}
        if duration is not None:
            layer["duration"] = round(min(duration, end - start - offset), 3)
        effects.append(layer)
    return {"effect": effect, "start": start, "end": end, **content, "sfx": effects}


def suggest_story_cues(words, length, intensity="balanced"):
    """Suggest matched story cues using the chosen density and sound treatment."""
    if not isinstance(intensity, str) or intensity not in CUES_PER_MINUTE:
        raise ValueError("Story cue intensity must be minimal, balanced, or bold.")
    minimal = intensity == "minimal"
    minimum_gap = 3 if minimal else .86
    cues, recent, last_by_kind = [], deque(), {}
    for index, (token, time) in enumerate(words):
        while recent and time - recent[0] >= 60:
            recent.popleft()
        if len(recent) >= CUES_PER_MINUTE[intensity] or (recent and time - recent[-1] < minimum_gap):
            continue
        for parts, kind, language in PATTERNS.get(token, ()):
            if time - last_by_kind.get(kind, -float("inf")) < EVENT_SPACING[kind]:
                continue
            if not event_matches(words, index, parts, kind, language):
                continue
            anchor = time
            if parts[0] == "me":
                verb_offset = 2 if parts[1] == "je" else 1
                anchor = words[index + verb_offset][1]
            cue = make_cue(kind, language, anchor, length)
            if cue is not None:
                if cues and cue["start"] < cues[-1]["end"]:
                    if cue["start"] - cues[-1]["start"] < 1.15:
                        break
                    cues[-1]["end"] = cue["start"]
                if minimal:
                    sound = cue["sfx"][0]
                    cue["sfx"] = [{**sound, "gain_db": sound["gain_db"] - 6}]
                cues.append(cue)
                recent.append(time)
                last_by_kind[kind] = time
            break
    return cues
