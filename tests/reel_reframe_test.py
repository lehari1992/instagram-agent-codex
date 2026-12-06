"""Track the pixels a reframe changes before placing a later caption."""

import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts"
sys.path.insert(0, str(SCRIPTS))


@unittest.skipIf(Image is None, "Install Pillow for the motion presets.")
class ReframeTests(unittest.TestCase):
    def setUp(self):
        self.frame = Image.new("RGB", (100, 160), "#101010")
        self.matte = Image.new("L", self.frame.size)
        ImageDraw.Draw(self.matte).rectangle((62, 72, 81, 111), fill=255)
        self.face = (.72, .575, .20, .25)

    def test_screen_reframe_transforms_face_and_matte_by_the_same_pixel_window(self):
        from reel_preset_canvas import Scene

        scene = Scene(self.frame, face=self.face, matte=self.matte)
        scene.reframe(2, .65, .55)
        self.assertTrue(scene.reframed)
        for result, expected in zip(scene.face, (.64, .55, .4, .5)):
            self.assertAlmostEqual(result, expected)
        self.assertEqual(scene.matte.point(lambda pixel: 255 if pixel >= 128 else 0).getbbox(), (44, 48, 84, 128))
        self.assertEqual(self.matte.getbbox(), (62, 72, 82, 112))

    def test_cinematic_geometry_reaches_following_caption_layer(self):
        from reel_preset_canvas import Preset
        from reel_presets import ALL_PRESETS, Layer, draw_frame

        observed = []
        inspect = Preset("Inspect", "test", lambda scene: observed.append((scene.face, scene.matte)), "Test geometry",
                         track=True, matte=True)
        frame_box = (0, 0, *self.frame.size)
        portrait = Layer("cinematic-portrait", 0, 1, frame_box, "lehari", "", "", ("neutral",), 26, (), ())
        observer = Layer("inspect-reframe", 0, 1, frame_box, "lehari", "", "", (), None, (), ())
        tracker = SimpleNamespace(update=lambda *_args, **_kwargs: (self.face, self.matte))
        with patch.dict(ALL_PRESETS, {"inspect-reframe": inspect}):
            draw_frame(self.frame, 15, 30, [portrait, observer], {}, tracker, {}, {})
        face, matte = observed[0]
        self.assertGreater(face[2], self.face[2])
        self.assertNotEqual(face[0], self.face[0])
        left, top, right, bottom = matte.point(lambda pixel: 255 if pixel >= 128 else 0).getbbox()
        self.assertAlmostEqual(face[0], (left + right) / (2 * self.frame.width), places=2)
        self.assertAlmostEqual(face[1], (top + bottom) / (2 * self.frame.height), places=2)
        self.assertEqual(self.matte.getbbox(), (62, 72, 82, 112))

    def test_untracked_auto_caption_stays_below_the_center_but_explicit_side_sticks(self):
        from presets_ig_master_caption import spaces
        from reel_preset_canvas import Scene

        scene = Scene(self.frame)
        mode, bounds, _ = list(spaces(scene, "auto"))[0]
        self.assertEqual(mode, "lower")
        self.assertEqual(bounds[1:4:2], (.66, .82))
        for position in ("left", "right"):
            with self.subTest(position=position):
                self.assertEqual([candidate[0] for candidate in spaces(scene, position)], [position])
