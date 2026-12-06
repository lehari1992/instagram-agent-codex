#!/usr/bin/env python3
"""Prepare a private Reel speech runtime from pinned public dependencies."""

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

MODEL_REVISION = "d90ca5fe260221311c53c58e660288d3deb8d356"
MODEL_URL = f"https://huggingface.co/Systran/faster-whisper-tiny/resolve/{MODEL_REVISION}/"
MODEL_FILES = {
    "config.json": "a73a28cdfe1c43ccc7202fa333d1f89c202477271407ae9a7f19afa52039cac8",
    "model.bin": "dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1",
    "tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
    "vocabulary.txt": "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
}
VERSION = "1.2.1"
FACE_VERSION = "4.12.0.88"
PILLOW_VERSION = "13.0.0"


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def dependency(python, package, expected):
    query = "import importlib.metadata,sys; print(importlib.metadata.version(sys.argv[1]))"
    found = subprocess.run([str(python), "-c", query, package], capture_output=True, text=True, timeout=15)
    if found.returncode or found.stdout.strip() != expected:
        subprocess.run([
            str(python), "-m", "pip", "install", "--disable-pip-version-check", "--no-input",
            f"{package}=={expected}",
        ], check=True, timeout=130, stdout=sys.stderr)


def download_if_needed(path, expected):
    if path.is_file() and checksum(path) == expected:
        return
    descriptor, temporary = tempfile.mkstemp(dir=path.parent)
    os.close(descriptor)
    staging = Path(temporary)
    try:
        subprocess.run([
            "curl", "--fail", "--silent", "--show-error", "--location",
            "--proto", "=https", "--proto-redir", "=https", "--max-time", "90",
            "--output", str(staging), MODEL_URL + path.name,
        ], check=True, timeout=100)
        if checksum(staging) != expected:
            raise ValueError(f"Model checksum mismatch for {path.name}.")
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def setup(cache, face):
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    with sqlite3.connect(cache / "setup.sqlite3", timeout=40) as lock:
        lock.execute("BEGIN IMMEDIATE")
        runtime = cache / "speech-venv"
        python = runtime / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if not python.is_file():
            venv.EnvBuilder(with_pip=True).create(runtime)
        dependency(python, "faster-whisper", VERSION)
        if face:
            dependency(python, "opencv-python-headless", FACE_VERSION)
            dependency(python, "Pillow", PILLOW_VERSION)
        model_dir = cache / "faster-whisper-tiny"
        model_dir.mkdir(mode=0o700, exist_ok=True)
        for filename, digest in MODEL_FILES.items():
            download_if_needed(model_dir / filename, digest)
    return {"python": str(python), "model": str(model_dir), "revision": MODEL_REVISION, "face_tracking": face}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache" / "lehari-reels")
    parser.add_argument("--with-face", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(setup(args.cache.expanduser().resolve(), args.with_face), indent=2))
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
        print(f"Reel speech setup: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
