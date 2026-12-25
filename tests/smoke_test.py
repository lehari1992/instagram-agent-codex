"""Offline checks for the packaged skills and their command-line tools."""

import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/instagram-agent-codex"
SKILLS = PLUGIN / "skills"
NAMES = {
    "ig-audit", "ig-caption", "ig-carousel", "ig-comment", "ig-dm", "ig-human",
    "ig-plan", "ig-profile", "ig-reel", "ig-reply", "ig-repurpose", "ig-story", "ig-viral",
    "lehari-instagram-growth", "lehari-content-principles",
}
sys.dont_write_bytecode = True


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run_tool(tool, *args, text="", cwd=ROOT):
    return subprocess.run(
        [sys.executable, "-B", str(SKILLS / tool), *args],
        capture_output=True, text=True, input=text, cwd=cwd, check=False,
    )


class PluginTests(unittest.TestCase):
    def test_discovery_files(self):
        portable = read_json(PLUGIN / "plugin.json")
        compatibility = read_json(PLUGIN / ".codex-plugin/plugin.json")
        market = read_json(ROOT / ".agents/plugins/marketplace.json")
        config = tomllib.loads((ROOT / ".codex/config.toml").read_text())
        self.assertEqual(portable["name"], compatibility["name"])
        self.assertEqual(portable["version"], compatibility["version"])
        self.assertEqual((PLUGIN / compatibility["skills"]).resolve(), SKILLS)
        selected = market["plugins"][0]
        self.assertEqual((ROOT / selected["source"]["path"]).resolve(), PLUGIN)
        self.assertTrue(config["plugins"][f"{selected['name']}@{market['name']}"]["enabled"])
        self.assertEqual({p.parent.name for p in SKILLS.glob("*/SKILL.md")}, NAMES)
        for name in NAMES:
            with self.subTest(skill=name):
                content = (SKILLS / name / "SKILL.md").read_text()
                self.assertTrue(content.startswith(f"---\nname: {name}\ndescription:"))
                self.assertNotIn("~/.claude/", content)
                for target in re.findall(r"\]\((\.[^\s)]+)\)", content):
                    self.assertTrue((SKILLS / name / target).is_file(), target)
                ui = (SKILLS / name / "agents/openai.yaml").read_text()
                self.assertIn(f"${name}", ui)
        self.assertIn("Copyright (c) 2026 Jake Schincariol", (PLUGIN / "LICENSE").read_text())

    def test_upstream_resources(self):
        hooks = read_json(SKILLS / "ig-reel/hooks.json")
        ids = {row["id"] for row in hooks["hooks"]}
        self.assertEqual(ids, set(range(1, 27)))
        self.assertEqual(set(hooks["classify_order"]), ids)
        for row in hooks["hooks"]:
            re.compile(row["match"], re.IGNORECASE)
        rubric = read_json(SKILLS / "ig-profile/rubric.json")
        self.assertEqual(len(rubric["items"]), 12)
        self.assertEqual(sum(row["points"] for row in rubric["items"]), 100)
        lexicon = read_json(SKILLS / "ig-human/slop.json")
        self.assertEqual(len(lexicon["words"]) + len(lexicon["phrases"]), 154)
        self.assertTrue((PLUGIN / "templates/voice.md").is_file())

    def test_reel_hooks_and_timing(self):
        hook = run_tool("ig-reel/hookscore.py", "--hook", "I lost $18,000 on one missing contract.", "--json")
        self.assertEqual(hook.returncode, 0, hook.stderr)
        self.assertEqual(len(json.loads(hook.stdout)["checks"]), 5)
        result = run_tool("ig-reel/beats.py", "--json", text="Šta dobiješ sa 6 kvadrata?\nJoš kvadrata za kuhinju.\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["total_words"], 9)
        self.assertTrue(any("kvadrata" in line for line in data["notes"]))
        self.assertEqual(run_tool("ig-reel/beats.py", "--wpm", "0", text="One beat").returncode, 2)

    def test_caption_linter(self):
        result = run_tool(
            "ig-caption/caption.py", "--json", "--keywords", "plan stana",
            text="Sačuvaj plan stana od 42 m².\n\n#Šenžen #CrnaGora #kuća #stan #plan #dizajn",
        )
        data = json.loads(result.stdout)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(data["hashtags"]), 6)
        self.assertIn("#Šenžen", data["hashtags"])
        self.assertEqual(data["verdict"], "FIX")

    def test_humanizer_and_detector(self):
        result = run_tool("ig-human/humanize.py", "--json", text="We leverage a plan — here's why.\u200b https://example.org/leverage")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertNotIn("—", data["text"])
        self.assertNotIn("\u200b", data["text"])
        self.assertIn("https://example.org/leverage", data["text"])
        checks = run_tool("ig-human/detect.py", "--json", text=data["text"])
        self.assertEqual(checks.returncode, 0, checks.stderr)
        self.assertEqual(len(json.loads(checks.stdout)["checks"]), 5)

    def test_swipe_ranking_and_markdown(self):
        rows = ("account\tfollowers\tmedian\tviews\thook\turl\n"
                "@a\t5K\t1.2K\t12K\tNobody tells you this\thttps://example.org/a\n"
                "@b\t100\t\t12000\tI lost money last week\t\n"
                "@c\t3K\t2,000\t2K\tStop doing this\t\n"
                "@d\t4K\t1,000\t0\tWhat did you do\t\n"
                "@e\t\t\t700\tA different line\t\n"
                "@f\t0\t\thidden\tMissing count\t\n")
        with tempfile.TemporaryDirectory() as directory:
            result = run_tool("ig-viral/swipe.py", "--out", "swipe.md", "--json", text=rows, cwd=directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["cohort_sizes"], {"account median": 3, "follower count": 1, "unavailable": 1})
            self.assertEqual([row["account"] for row in data["reels"]], ["@a", "@c", "@d", "@b", "@e"])
            self.assertEqual([row["outlier"] for row in data["reels"]], [10, 1, 0, 120, None])
            self.assertEqual(data["reels"][0]["formula_id"], 3)
            self.assertIn("https://example.org/a", (Path(directory) / "swipe.md").read_text())

    def test_carousel_renderer_plumbing(self):
        script = SKILLS / "ig-carousel/render.py"
        spec = importlib.util.spec_from_file_location("carousel_renderer", script)
        renderer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(renderer)

        def capture_image(command, **kwargs):
            target = Path(next(arg.split("=", 1)[1] for arg in command if arg.startswith("--screenshot=")))
            target.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR" + struct.pack(">II", 1080, 1350))
            return subprocess.CompletedProcess(command, 0, "", "")

        with tempfile.TemporaryDirectory() as directory, patch.object(renderer.subprocess, "run", side_effect=capture_image):
            root = Path(directory).resolve()
            slides = [root / "A.html", root / "B.html"]
            for slide in slides:
                slide.write_text("<p>Slide</p>")
            output = root / "rendered"
            paths = renderer.render("browser", slides, output)
            self.assertEqual([path.name for path in paths], ["slide-01.png", "slide-02.png"])
            with self.assertRaisesRegex(ValueError, "already exists"):
                renderer.render("browser", slides, output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
