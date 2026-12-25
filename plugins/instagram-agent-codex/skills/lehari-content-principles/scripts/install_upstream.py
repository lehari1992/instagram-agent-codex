#!/usr/bin/env python3
"""Install or verify the author's pinned, complete Content Principles files locally."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

URL = "https://github.com/aiwithremy/content-principles.git"
REVISION = "18f96703c98763b9c3bd647a46f2e031bda4a29d"
FILES = {
    "README.md": "76114f388435be42b9fd191d4171a793c0d7778133e0f324977c6f68cc608711",
    "content-principles/SKILL.md": "7b75473627809aeedc9e3f8179f16fcdd4a4b6155f565ee312cebc14bcb82aee",
}
DIRECTORY = ".lehari-content-principles"


def valid(root):
    if root.is_symlink() or not root.is_dir():
        return False
    for name, digest in FILES.items():
        path = root / name
        if any(part.is_symlink() for part in (path, *path.parents) if part != root.parent):
            return False
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            return False
    return True


def state(root):
    exists = root.exists() or root.is_symlink()
    return {
        "status": "verified" if valid(root) else ("unverified" if exists else "not-installed"),
        "revision": REVISION,
        "source": URL,
        "skill": str(root / "content-principles/SKILL.md"),
    }


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, timeout=90,
    ).stdout


def fetch(work):
    # Fetch only the reviewed revision; never run any code from upstream.
    git(work, "init", "-q")
    git(work, "fetch", "--quiet", "--depth", "1", URL, REVISION)
    if git(work, "rev-parse", "FETCH_HEAD").decode().strip() != REVISION:
        raise ValueError("Unexpected Git revision")
    if set(git(work, "ls-tree", "-r", "--name-only", REVISION).decode().splitlines()) != set(FILES):
        raise ValueError("Unexpected upstream file list")
    result = {}
    for name, digest in FILES.items():
        data = git(work, "show", f"{REVISION}:{name}")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Upstream digest mismatch")
        result[name] = data
    return result


def install(root):
    current = state(root)["status"]
    if current == "verified":
        return
    if current == "unverified":
        raise ValueError("Existing installation differs from the pinned source; preserve it and review manually.")
    with tempfile.TemporaryDirectory(prefix=".lehari-content-install-", dir=root.parent) as tmp:
        work = Path(tmp) / "git"
        work.mkdir()
        data = fetch(work)
        staged = Path(tmp) / "source"
        for name, payload in data.items():
            dest = staged / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(payload)
        if not valid(staged):
            raise ValueError("Downloaded files failed verification")
        if root.exists() or root.is_symlink():
            raise ValueError("Destination appeared during installation; nothing overwritten")
        staged.rename(root)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "install"))
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="Existing project directory (default: current directory)")
    args = parser.parse_args(argv)
    project = args.project.expanduser().resolve()
    if not project.is_dir():
        parser.error("--project must be an existing directory")
    root = project / DIRECTORY
    try:
        if args.command == "install":
            install(root)
        result = state(root)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["status"] == "verified" else 1
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        # Do not echo Git stderr, environment, or credentials.
        message = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        print(json.dumps({"status": "error", "reason": message, "source": URL}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
