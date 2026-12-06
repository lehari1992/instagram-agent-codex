"""Regression checks for using a saved brand through the Reel renderer."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

try:
    from PIL import Image
except ImportError:
    Image = None

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts"
sys.path.insert(0, str(SCRIPTS))


@unittest.skipIf(Image is None, "Install Pillow for the motion preset pack.")
class ReelBrandRenderTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write_json(self, path, document):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document), encoding="utf-8")
        return path

    def test_relative_brand_changes_palette_and_explicit_override_wins(self):
        from reel_presets import draw_frame, load_project

        self.write_json(self.folder / "brand.json", {
            "colors": {"bg": "#12696D", "accent": "#A5FF61"}, "fonts": {"heading": "Anton"},
        })
        project = self.write_json(self.folder / "edits" / "plan.json", {
            "brand": "../brand.json", "layers": [{"effect": "lineup", "start": 0, "end": 2, "labels": ["Test"]}],
        })
        alternate = self.write_json(self.folder / "alt.json", {"colors": {"bg": "#C93542"}})
        frame = Image.new("RGB", (180, 320))
        tracker = SimpleNamespace(update=lambda *_args, **_kwargs: (None, None))
        for source, expected in ((None, (18, 105, 109)), (alternate, (201, 53, 66))):
            with self.subTest(source=source):
                layers, sounds = load_project(project, 4, 180, 320, brand=source)
                result = draw_frame(frame, 40, 30, layers, {}, tracker, {}, {})
                self.assertIn(expected, {rgb for _, rgb in result.getcolors(180 * 320)})
                self.assertFalse(sounds)

    def test_role_uses_bundled_face_and_preserves_italic(self):
        from reel_preset_canvas import Scene

        scene = Scene(Image.new("RGB", (540, 960)), fonts={"heading": "anton", "serif": "instrument serif"})
        self.assertEqual(scene.typeface(32, "condensed", "bold", "Follow").getname()[0], "Anton")
        self.assertEqual(scene.typeface(32, "italic", "regular", "Follow").getname(), ("Instrument Serif", "Italic"))
        unbranded = Scene(scene.source)
        self.assertEqual(scene.typeface(32, "marker", "regular", "Follow").getname(),
                         unbranded.typeface(32, "marker", "regular", "Follow").getname())

    def test_story_carries_profile_and_uses_intensity(self):
        from reel_presets import load_plan, main

        profile = self.write_json(self.folder / "brand.json", {"intensity": "minimal"})
        transcript = self.write_json(self.folder / "transcript.json", {"segments": [{"words": [
            {"text": "messaged", "start": 1.0}, {"text": "me", "start": 1.25},
        ]}]})
        output = self.folder / "edits" / "story.json"
        argv = ["reel_presets.py", "story", "source.mp4", str(transcript), str(output), "--brand", str(profile)]
        with patch.object(sys, "argv", argv), patch("reel_presets.input_video", return_value=(None, 4)):
            with redirect_stdout(StringIO()):
                self.assertEqual(main(), 0)
        document = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(document["brand"], "../brand.json")
        self.assertEqual(len(document["layers"][0]["sfx"]), 1)
        self.assertEqual(load_plan(output, 4, 540, 960)[0].brand.intensity, "minimal")

    def test_simple_studio_passes_bundled_fonts_and_brand_colors_to_ffmpeg(self):
        from reel_studio import main

        profile = self.write_json(self.folder / "brand.json", {
            "colors": {"bg": "#12696D", "ink": "#A5FF61"},
            "fonts": {"heading": "Anton", "caption": "editorial italic"},
        })
        source = self.folder / "source.mp4"
        output = self.folder / "result.mp4"
        captions = self.folder / "captions.srt"
        captions.write_text("1\n00:00:00,100 --> 00:00:02,500\nCaption\n", encoding="utf-8")
        argv = ["reel_studio.py", "render", str(source), str(output), "--brand", str(profile),
                "--hook", "Title", "--captions", str(captions), "--style", "minimal"]

        def capture_ffmpeg(program, args, cwd):
            self.assertEqual(program, "ffmpeg")
            filters = args[args.index("-vf") + 1]
            self.assertIn("fontfile=heading-font.ttf", filters)
            self.assertIn("fontcolor=0xA5FF61:box=1:boxcolor=0x12696D", filters)
            self.assertIn("fontsdir=caption-fonts:force_style='FontName=Playfair Display,Italic=1", filters)
            self.assertIn("OutlineColour=&H006D6912", filters)
            self.assertIn("PrimaryColour=&H0061FFA5", filters)
            self.assertTrue((cwd / "heading-font.ttf").is_file())
            self.assertTrue((cwd / "caption-fonts" / "caption-font.ttf").is_file())
            (cwd / "reel.mp4").write_bytes(b"example")

        with patch.object(sys, "argv", argv), patch("reel_studio.input_video", return_value=(source, 4)):
            with redirect_stdout(StringIO()), patch("reel_studio.run", side_effect=capture_ffmpeg):
                self.assertEqual(main(), 0)
        self.assertTrue(output.is_file())
