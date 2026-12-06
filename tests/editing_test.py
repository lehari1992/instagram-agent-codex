"""Regression checks for verified local video intake and effects placement."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts"
sys.path.insert(0, str(SCRIPTS))
import reel_effects
import reel_intake


class EditingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def effects(self, layers, panel="full"):
        path = self.folder / "effects.json"
        path.write_text(json.dumps({"panel": panel, "layers": layers}), encoding="utf-8")
        return reel_effects.parse(path, 5)

    def test_preset_placement_and_custom_clipping(self):
        base = {"effect": "headline", "start": 0, "end": 1, "text": "Review the file"}
        preset, layers = self.effects([
            base, dict(base, panel="bottom"), dict(base, panel="left"), dict(base, panel="right"),
            dict(base, region=[0.1, 0.1, 0.2, 0.25]),
        ], panel="top")
        _, ass = reel_effects.build_effects(preset, layers)
        for clip in ("0,0,1080,960", "0,960,1080,1920", "0,0,540,1920", "540,0,1080,1920", "108,192,324,672"):
            self.assertIn(f"clip({clip})", ass)

    def test_reject_ambiguous_or_outside_regions(self):
        layer = {"effect": "progress", "start": 0, "end": 3}
        for placement in ({"panel": "top", "region": [0, 0, 1, 1]}, {"region": [0.8, 0, 0.3, 1]}):
            with self.subTest(placement=placement), self.assertRaises(reel_effects.StudioError):
                self.effects([dict(layer, **placement)])

    def test_zip_video_uses_local_filename(self):
        source = self.folder / "input.zip"
        stage = self.folder / "stage"
        stage.mkdir()
        with zipfile.ZipFile(source, "w") as archive:
            archive.writestr("DCIM/IMG_0001.MOV", b"test phone attachment")
        path, title = reel_intake.extract_uploaded_clip(source, stage)
        self.assertEqual(title, "IMG_0001.MOV")
        self.assertEqual(path, stage / "source-video.mov")
        self.assertEqual(path.read_bytes(), b"test phone attachment")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is unavailable")
    def test_real_render_targets_only_selected_pane(self):
        source = self.folder / "base.mp4"
        output = self.folder / "output.mp4"
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=240x426:d=3.2:r=30",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=3.2", "-c:v", "libx264",
            "-c:a", "aac", str(source),
        ], check=True)
        self.effects([{
            "effect": "grade", "look": "mono", "start": 0, "end": 2, "panel": "top",
        }])
        subprocess.run([
            sys.executable, "-B", str(SCRIPTS / "reel_effects.py"), "render", str(source),
            str(self.folder / "effects.json"), str(output),
        ], check=True, capture_output=True, text=True)
        probe = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height", "-of", "json", str(output),
        ]))
        self.assertEqual(probe["streams"][0], {"codec_name": "h264", "width": 1080, "height": 1920})
        self.assertEqual(probe["streams"][1]["codec_name"], "aac")
        def rgb(y):
            return subprocess.check_output([
                "ffmpeg", "-v", "error", "-ss", "1", "-i", str(output), "-vf",
                f"crop=4:4:100:{y},format=rgb24", "-frames:v", "1", "-f", "rawvideo", "-",
            ])[:3]
        top, bottom = rgb(200), rgb(1200)
        self.assertLess(max(top) - min(top), 8)
        self.assertGreater(max(bottom) - min(bottom), 190)


if __name__ == "__main__":
    unittest.main()
