"""The IG Master additions are usable via the normal renderer and library CLI."""

from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts"
sys.path.insert(0, str(SCRIPTS))


@unittest.skipUnless(find_spec("PIL"), "Install Pillow for the reel presets.")
class IGMasterTests(unittest.TestCase):
    def test_master_visuals_change_a_frame_without_external_assets(self):
        from PIL import Image, ImageChops
        from reel_presets import MASTER
        from reel_preset_canvas import Scene

        frame = Image.new("RGB", (360, 640), "#829791")
        self.assertEqual(len(MASTER), 7)
        for slug in MASTER:
            with self.subTest(slug=slug):
                scene = Scene(frame, p=.53, seconds=1.25, duration=2.4, title="Follow back?",
                              subtitle="New message", face=(.42, .26, .19, .15), typography="reference")
                MASTER[slug].draw(scene)
                output = scene.finish()
                self.assertEqual(output.size, frame.size)
                self.assertIsNotNone(ImageChops.difference(frame, output).getbbox())

    def test_library_reports_reference_license_and_lists_approved_local_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "story-still.png").touch()
            (directory / ".credential.txt").touch()
            command = [sys.executable, str(SCRIPTS / "reel_library.py"), "--json", "--assets", tmp]
            entries = json.loads(subprocess.check_output(command))
        self.assertEqual(sum(item["kind"] == "visual" for item in entries), 70)
        self.assertEqual(sum(item["kind"] == "sound" for item in entries), 10)
        self.assertEqual(sum(item["kind"] == "external" for item in entries), 22)
        reference_presets = {item["id"]: item["preset"] for item in entries if "Cindy Zhu" in item.get("source", "")}
        self.assertEqual(reference_presets, {"react-three-fiber": "orbit-object-3d",
                                            "liquid-glass-js": "refract-glass",
                                            "shadergradient": "flow-gradient",
                                            "liquid-logo": "chrome-logo"})
        self.assertTrue(set(reference_presets.values()) <= {item["id"] for item in entries if item["kind"] == "visual"})
        profile = next(item for item in entries if item["id"] == "vibha-video-effects")
        self.assertIn("Noncommercial", profile["license"])
        self.assertEqual([item["id"] for item in entries if item["kind"] == "project"], ["story-still.png"])
