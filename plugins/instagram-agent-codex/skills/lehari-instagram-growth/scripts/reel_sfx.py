"""Generate short, original sound effects for reel edits with no downloads."""

from argparse import ArgumentParser
from array import array
from math import exp, isfinite, pi, sin, tau
from pathlib import Path
from random import Random
from sys import byteorder
import wave


SFX_DEFAULT_DURATIONS = {
    "click": 0.10,
    "swoosh": 0.44,
    "riser": 1.35,
    "crack": 0.16,
    "phone-ring": 1.26,
    "vibration": 0.70,
    "notification": 0.49,
    "keyboard": 0.72,
    "pop": 0.18,
    "dismiss": 0.32,
}
SFX_NAMES = tuple(SFX_DEFAULT_DURATIONS)
_ALIASES = {
    "whoosh": "swoosh",
    "ring": "phone-ring",
    "buzz": "vibration",
    "typing": "keyboard",
    "snap": "crack",
}

# Peaks leave room for a separate level adjustment when mixed under narration.
_PEAKS = {
    "click": 0.45,
    "swoosh": 0.46,
    "riser": 0.44,
    "crack": 0.46,
    "phone-ring": 0.36,
    "vibration": 0.37,
    "notification": 0.33,
    "keyboard": 0.37,
    "pop": 0.43,
    "dismiss": 0.37,
}


def _edge(time: float, length: float, attack: float, release: float) -> float:
    return sin(min(1, time / attack, (length - time) / release) * pi / 2) ** 2


def _transient(
    samples: array,
    rate: int,
    random: Random,
    *,
    start: float = 0.0,
    length: float = 0.1,
    pitch: float = 1_100.0,
    gain: float = 1.0,
    wood: float = 0.0,
) -> None:
    first = round(start * rate)
    count = min(len(samples) - first, round(length * rate))
    if count < 2:
        return
    length = (count - 1) / rate
    phase = previous = 0.0
    for offset in range(count):
        time = offset / rate
        white = random.uniform(-1, 1)
        tick = white - previous * 0.62
        previous = white
        phase += tau * min(pitch * (0.68 + 0.32 * exp(-time / 0.009)), rate * 0.20) / rate
        shell = sin(phase) + wood * sin(phase * 1.57)
        signal = (
            tick * 0.50 * exp(-time / 0.007)
            + shell * 0.53 * exp(-time / (0.011 + wood * 0.016))
        )
        samples[first + offset] += gain * signal * _edge(time, length, 0.0017, 0.012)


def _click(samples: array, rate: int, random: Random) -> None:
    _transient(samples, rate, random, pitch=1_350)


def _crack(samples: array, rate: int, random: Random) -> None:
    _transient(samples, rate, random, pitch=470, wood=0.74, length=0.135)
    _transient(samples, rate, random, start=0.012, pitch=2_200, gain=0.40, length=0.049)


def _keyboard(samples: array, rate: int, random: Random) -> None:
    time = 0.0
    length = len(samples) / rate
    while time < length:
        _transient(
            samples, rate, random, start=time, length=0.065,
            pitch=random.uniform(720, 1_440), gain=random.uniform(0.58, 1.0), wood=0.36,
        )
        time += random.uniform(0.092, 0.164)


def _airy_sweep(samples: array, rate: int, random: Random, kind: str) -> None:
    length = (len(samples) - 1) / rate
    if length <= 0:
        return
    low = high = phase = 0.0
    for index in range(len(samples)):
        time = index / rate
        progress = time / length
        if kind == "riser":
            motion = progress ** 1.3
            shape = (0.11 + 0.89 * motion) * _edge(time, length, 0.12, 0.07)
            pitch = 130 + 690 * motion
        elif kind == "dismiss":
            motion = (1 - progress) ** 1.8
            shape = (1 - progress) * _edge(time, length, 0.016, 0.07)
            pitch = 105 + 300 * motion
        else:
            motion = sin(pi * progress) ** 1.3
            shape = sin(pi * progress) ** 1.7
            pitch = 110 + 235 * motion
        white = random.uniform(-1, 1)
        lower = min(140 + 480 * motion, rate * 0.30)
        upper = min(960 + 3_800 * motion, rate * 0.43)
        low += (white - low) * (1 - exp(-tau * lower / rate))
        high += (white - high) * (1 - exp(-tau * upper / rate))
        phase += tau * min(pitch, rate * 0.42) / rate
        tone = 0.15 * sin(phase) + 0.08 * sin(phase * 1.44)
        samples[index] = (0.85 * (high - low) + tone) * shape


def _swoosh(samples: array, rate: int, random: Random) -> None:
    _airy_sweep(samples, rate, random, "swoosh")


def _riser(samples: array, rate: int, random: Random) -> None:
    _airy_sweep(samples, rate, random, "riser")


def _dismiss(samples: array, rate: int, random: Random) -> None:
    _airy_sweep(samples, rate, random, "dismiss")
    _transient(samples, rate, random, pitch=570, gain=0.22, length=0.047)


def _add_tone(
    samples: array,
    rate: int,
    start: float,
    length: float,
    frequency: float,
    gain: float,
    *,
    decay: float = 0.0,
    modulation: float = 0.0,
) -> None:
    first = round(start * rate)
    count = min(len(samples) - first, round(length * rate))
    if count < 2:
        return
    length = (count - 1) / rate
    frequency = min(frequency, rate * 0.29)
    for offset in range(count):
        time = offset / rate
        phase = tau * frequency * time
        tone = sin(phase + modulation * sin(tau * 17 * time)) + 0.15 * sin(phase * 1.386)
        envelope = _edge(time, length, 0.012, 0.072) * exp(-time * decay)
        samples[first + offset] += gain * tone * envelope


def _phone_ring(samples: array, rate: int, _random: Random) -> None:
    length = len(samples) / rate
    period = min(1.26, length)
    start = 0.0
    while start < length:
        _add_tone(samples, rate, start, 0.38 * period, 564, 0.61, modulation=0.19)
        _add_tone(samples, rate, start + 0.02 * period, 0.35 * period, 781, 0.28, decay=1.3)
        _add_tone(samples, rate, start + 0.47 * period, 0.32 * period, 591, 0.56, modulation=0.17)
        _add_tone(samples, rate, start + 0.49 * period, 0.29 * period, 845, 0.24, decay=1.4)
        start += period


def _notification(samples: array, rate: int, _random: Random) -> None:
    length = min(0.49, len(samples) / rate)
    _add_tone(samples, rate, 0.0, 0.66 * length, 713, 0.64, decay=8)
    _add_tone(samples, rate, 0.18 * length, 0.82 * length, 963, 0.52, decay=10)


def _vibration(samples: array, rate: int, random: Random) -> None:
    length = (len(samples) - 1) / rate
    if length <= 0:
        return
    cycle = min(length, 0.7)
    phase = 0.0
    for index in range(len(samples)):
        time = index / rate
        progress = (time % cycle) / cycle
        if progress <= 0.39:
            burst = progress / 0.39
        elif 0.53 <= progress <= 0.90:
            burst = (progress - 0.53) / 0.37
        else:
            continue
        pitch = min(85 + 64 * sin(pi * burst) ** 0.65, rate * 0.10)
        phase += tau * pitch / rate
        motor = sin(phase) + 0.58 * sin(phase * 2) + 0.23 * sin(phase * 3)
        motor += 0.13 * random.uniform(-1, 1)
        samples[index] = motor * sin(pi * burst) ** 1.25 * _edge(time, length, 0.015, 0.028)


def _pop(samples: array, rate: int, random: Random) -> None:
    count = min(len(samples), round(0.18 * rate))
    if count < 2:
        return
    length = (count - 1) / rate
    phase = 0.0
    for index in range(count):
        time = index / rate
        pitch = min(135 + 480 * exp(-time / 0.017), rate * 0.20)
        phase += tau * pitch / rate
        body = (sin(phase) + 0.24 * sin(phase * 1.76)) * exp(-time / 0.041)
        air = 0.11 * random.uniform(-1, 1) * exp(-time / 0.006)
        samples[index] = (body + air) * _edge(time, length, 0.004, 0.032)


_RENDERERS = {
    "click": _click,
    "swoosh": _swoosh,
    "riser": _riser,
    "crack": _crack,
    "phone-ring": _phone_ring,
    "vibration": _vibration,
    "notification": _notification,
    "keyboard": _keyboard,
    "pop": _pop,
    "dismiss": _dismiss,
}


def sound_samples(name: str, rate: int = 48_000, duration: float | None = None) -> array:
    """Return deterministic mono float samples in the range [-1, 1]."""
    name = "-".join(name.casefold().replace("_", " ").split())
    name = _ALIASES.get(name, name)
    if name not in _RENDERERS:
        raise ValueError(f"Unknown sound effect {name!r}. Choose from {', '.join(SFX_NAMES)}.")
    if not isinstance(rate, int) or isinstance(rate, bool) or rate <= 0:
        raise ValueError("Sample rate must be a positive integer.")
    if duration is None:
        duration = SFX_DEFAULT_DURATIONS[name]
    if not isfinite(duration) or duration <= 0:
        raise ValueError("Duration must be finite and greater than zero.")

    count = max(1, round(rate * duration))
    samples = array("f", [0.0]) * count
    _RENDERERS[name](samples, rate, Random(f"lehari-reel-sfx-v1:{name}"))
    peak = max(map(abs, samples))
    if peak > 0:
        gain = _PEAKS[name] / peak
        return array("f", (gain * sample for sample in samples))
    return samples


def write_sound(
    name: str, output: str | Path, rate: int = 48_000, duration: float | None = None
) -> Path:
    """Write a synthesized effect to a mono 16-bit PCM WAV file."""
    output = Path(output)
    samples = sound_samples(name, rate=rate, duration=duration)
    pcm = array("h", (round(sample * 32_767) for sample in samples))
    if byteorder == "big":
        pcm.byteswap()
    with wave.open(str(output), "wb") as file:
        file.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        file.writeframes(pcm.tobytes())
    return output


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="Show available effects and their default durations.")
    render = commands.add_parser("render", help="Write one effect as a WAV file.")
    render.add_argument("name")
    render.add_argument("output", type=Path)
    render.add_argument("--rate", type=int, default=48_000)
    render.add_argument("--duration", type=float)
    args = parser.parse_args()
    if args.command == "list":
        for name, duration in SFX_DEFAULT_DURATIONS.items():
            print(f"{name:<14} {duration:.2f} s")
        return
    try:
        write_sound(args.name, args.output, rate=args.rate, duration=args.duration)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
