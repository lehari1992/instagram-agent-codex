"""Place synthesized sound accents on the picture timeline."""

from array import array
from dataclasses import dataclass
from functools import lru_cache
import math
import sys
import wave

from reel_sfx import SFX_NAMES, sound_samples
from reel_studio import StudioError


RATE = 48000
BLOCK = 8192
BUS_LIMIT = 0.8
FIELDS = {"sound", "gain_db", "duration"}


@dataclass(frozen=True)
class SoundCue:
    sound: str
    start: float
    gain_db: float
    duration: float | None


def make_sound(entry, start):
    name = entry.get("sound")
    gain = entry.get("gain_db", -12)
    duration = entry.get("duration")
    if type(name) is not str or name not in SFX_NAMES:
        raise StudioError(f"Choose a known sound effect: {', '.join(SFX_NAMES)}.")
    if type(gain) not in (float, int) or not math.isfinite(gain) or not -40 <= gain <= 0:
        raise StudioError("Sound effect gain needs to be between -40 and 0 dB.")
    if "duration" in entry and (type(duration) not in (float, int) or not .04 <= duration <= 5):
        raise StudioError("Sound effect duration needs to be between 0.04 and 5 seconds.")
    return SoundCue(name, round(start, 6), gain, duration)


@lru_cache(maxsize=32)
def samples(sound, duration):
    return sound_samples(sound, rate=RATE, duration=duration)


def write_track(path, cues, length):
    """Write sparse sound cues to one sample-aligned mono WAV, using a bounded buffer."""
    limit = round(length * RATE)
    clips = []
    for cue in sorted(cues, key=lambda event: event.start):
        start = round(cue.start * RATE)
        values = samples(cue.sound, cue.duration)
        end = min(limit, start + len(values))
        if end > start:
            clips.append((start, end, values, 10 ** (cue.gain_db / 20)))
    if not clips:
        raise StudioError("The supplied sound effects do not overlap the video.")

    stop = max(end for _, end, _, _ in clips)
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        pending = iter(clips)
        next_clip = next(pending, None)
        active = []
        for begin in range(0, stop, BLOCK):
            end = min(begin + BLOCK, stop)
            active = [clip for clip in active if clip[1] > begin]
            while next_clip is not None and next_clip[0] < end:
                active.append(next_clip)
                next_clip = next(pending, None)
            if not active:
                stream.writeframesraw(b"\x00\x00" * (end - begin))
                continue
            mix = [0.0] * (end - begin)
            for first, last, values, gain in active:
                for i in range(max(begin, first), min(end, last)):
                    mix[i - begin] += values[i - first] * gain
            pcm = array("h", (round(max(-BUS_LIMIT, min(BUS_LIMIT, s)) * 32767) for s in mix))
            if sys.byteorder != "little":
                pcm.byteswap()
            stream.writeframesraw(pcm.tobytes())
    return path
