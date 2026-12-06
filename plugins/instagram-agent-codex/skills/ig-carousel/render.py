#!/usr/bin/env python3
"""Render local carousel HTML pages into ordered 1080 × 1350 PNGs."""

import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile


WIDTH, HEIGHT = 1080, 1350
BROWSER_PATHS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
)
BROWSER_COMMANDS = ("google-chrome", "chromium", "chromium-browser", "msedge")


def find_browser(requested):
    candidates = (requested,) if requested else (*BROWSER_PATHS, *BROWSER_COMMANDS)
    for candidate in candidates:
        executable = shutil.which(candidate)
        if executable:
            return executable
    raise ValueError("Chromium browser unavailable. Pass --browser with its executable path.")


def png_size(path):
    with path.open("rb") as image:
        header = image.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"{path.name} is not a PNG image")
    return struct.unpack(">II", header[16:24])


def render(browser, slides, output):
    if output.exists():
        raise ValueError(f"Choose a new output directory. {output} already exists.")
    if len(slides) > 20:
        raise ValueError("Render at most 20 slides in a set.")
    for slide in slides:
        if not slide.is_file() or slide.suffix.lower() not in (".html", ".htm"):
            raise ValueError(f"Expected a local HTML file: {slide}")

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".carousel-", dir=output.parent) as tmp:
        temporary = Path(tmp)
        deck = temporary / "slides"
        deck.mkdir()
        for number, slide in enumerate(slides, start=1):
            target = deck / f"slide-{number:02d}.png"
            command = [
                browser,
                "--headless",
                "--no-first-run",
                "--no-default-browser-check",
                "--hide-scrollbars",
                "--force-device-scale-factor=1",
                f"--user-data-dir={temporary / 'browser-profile'}",
                f"--window-size={WIDTH},{HEIGHT}",
                f"--screenshot={target}",
                slide.as_uri(),
            ]
            result = subprocess.run(command, capture_output=True, text=True, timeout=45)
            if result.returncode or not target.is_file():
                detail = (result.stderr or result.stdout).strip().splitlines()
                message = detail[-1] if detail else f"browser exited with status {result.returncode} before writing a screenshot"
                raise ValueError(f"Slide {number} could not render: {message}")
            dimensions = png_size(target)
            if dimensions != (WIDTH, HEIGHT):
                raise ValueError(f"Slide {number} has unexpected dimensions {dimensions}.")
        deck.rename(output)
    return list(sorted(output.glob("slide-*.png")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for the rendered PNGs")
    parser.add_argument("slides", type=Path, nargs="+", help="local HTML pages in upload order")
    parser.add_argument("--browser", help="path to a Chrome, Chromium or Edge executable")
    args = parser.parse_args()
    try:
        paths = render(
            find_browser(args.browser),
            [slide.resolve() for slide in args.slides],
            args.output.resolve(),
        )
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
