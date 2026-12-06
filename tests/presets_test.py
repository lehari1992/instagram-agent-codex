"""Regression checks for the 56-preset manifest and animations."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageDraw
except ImportError:
    Image = None

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts"
sys.path.insert(0, str(SCRIPTS))


@unittest.skipIf(Image is None, "Install Pillow for the motion preset pack.")
class PresetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from reel_presets import PRESETS, StudioError, load_plan, plan_ramps, tempo
        from reel_preset_canvas import Scene

        cls.presets = PRESETS
        cls.scene = Scene
        cls.error = StudioError
        cls.load_plan = staticmethod(load_plan)
        cls.plan_ramps = staticmethod(plan_ramps)
        cls.tempo = staticmethod(tempo)

    def test_all_presets_draw_distinct_motion(self):
        self.assertEqual(len(self.presets), 56)
        original = Image.new("RGB", (180, 320), "#304157")
        draw = ImageDraw.Draw(original)
        draw.rectangle((20, 20, 80, 130), fill="#E8AE7C")
        draw.ellipse((75, 110, 145, 230), fill="#BBD48E")
        photo = Image.new("RGB", (96, 100), "#C3AEE9")
        matte = Image.new("L", original.size)
        ImageDraw.Draw(matte).ellipse((78, 115, 137, 240), fill=255)
        seen = set()
        for name, effect in self.presets.items():
            with self.subTest(effect=name):
                frames = []
                for progress in (.08, .27, .49, .78, .94):
                    scene = self.scene(original, p=progress, seconds=progress * 2, duration=2,
                                       index=round(progress*60), title="Detail", labels=("One", "Two", "Three"),
                                       value=72, points=(12, 18, 16, 25), images=(photo, original),
                                       face=(.58, .52, .22, .25), matte=matte, waveform=(.12, .4, .6, .05)*24)
                    effect.draw(scene)
                    result = scene.finish()
                    self.assertEqual(result.size, original.size)
                    self.assertEqual(result.mode, "RGB")
                    frames.append(result.tobytes())
                self.assertGreater(len(set(frames)), 1)
                seen.add(hashlib.sha256(frames[2]).hexdigest())
        self.assertGreater(len(seen), 51)

    def test_spoken_occurrence_custom_region_and_true_ramp(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "plan.json"
            transcript = Path(folder) / "transcript.json"
            transcript.write_text(json.dumps({"segments":[
                {"words":[{"word":"Čuvaš","start":1},{"word":"vrijeme","start":1.2},
                          {"word":"cuvas","start":3},{"word":"vrijeme","start":3.2}]}]}))
            project.write_text(json.dumps({"transcript":transcript.name,"layers":[
                {"effect":"orbit","when":"čuvaš vrijeme","occurrence":2,"lead":.1,"duration":1.2,
                 "region":[.1,.2,.4,.5]},
                {"effect":"speed-ramp","start":4,"end":5,"speed":4}
            ]}))
            layers = self.load_plan(project, 6, 540, 960)
            self.assertAlmostEqual(layers[0].start, 2.9)
            self.assertEqual(layers[0].box, (54, 192, 270, 672))
            segments = self.plan_ramps(layers, 6)
            self.assertEqual(segments[0], (0, 4, 1))
            self.assertEqual(segments[-1], (5, 6, 1))
            speeds = [speed for _, _, speed in segments[1:-1]]
            self.assertEqual(speeds, sorted(speeds))
            self.assertGreater(speeds[-1], 3.4)
            self.assertEqual(self.tempo(4), "atempo=2,atempo=2.00000000")

    def test_conflicting_placement_raises(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "plan.json"
            project.write_text(json.dumps({"layers":[{"effect":"orbit","start":0,"end":1,"panel":"top",
                                                         "region":[.1,.2,.4,.5]}]}))
            with self.assertRaisesRegex(self.error, "panel or region"):
                self.load_plan(project, 6, 540, 960)

    def test_catalog_preserves_originals_and_includes_new_presets(self):
        command = [sys.executable, str(SCRIPTS / "reel_presets.py"), "catalog"]
        original = json.loads(subprocess.check_output(command))
        expanded = json.loads(subprocess.check_output([*command, "--all"]))
        names = {entry["effect"] for entry in original}
        expanded_names = {entry["effect"] for entry in expanded}
        self.assertEqual(len(names), 56)
        self.assertEqual(len(expanded), 70)
        self.assertEqual(expanded[:len(original)], original)
        self.assertEqual(expanded_names - names,
                         {"editorial-reveal", "frosted-inbox", "editorial-split", "contrast-stamp",
                          "message-typing", "phone-alert", "follow-click",
                          "cinematic-portrait", "kinetic-caption", "story-cutaway",
                          "orbit-object-3d", "refract-glass", "flow-gradient", "chrome-logo"})

    def test_project_look_applies_with_per_layer_overrides(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "plan.json"
            data = {"typography": "reference", "motion": "editorial", "depth": .55, "layers": [
                {"effect": "editorial-reveal", "start": 0, "end": 1},
                {"effect": "orbit", "start": 1, "end": 2, "typography": "classic", "motion": "off", "depth": 0},
            ]}
            project.write_text(json.dumps(data))
            first, second = self.load_plan(project, 3, 540, 960)
            self.assertEqual((first.typography, first.motion, first.depth), ("reference", "editorial", .55))
            self.assertEqual((second.typography, second.motion, second.depth), ("classic", "off", 0))
            del data["typography"], data["motion"], data["depth"]
            project.write_text(json.dumps(data))
            first, second = self.load_plan(project, 3, 540, 960)
            self.assertEqual((first.typography, first.motion, first.depth), ("reference", "off", 0))
            self.assertEqual((second.typography, second.motion, second.depth), ("classic", "off", 0))
            for option, invalid in (("typography", "unknown"), ("motion", "unknown"), ("depth", 1.1)):
                with self.subTest(option=option):
                    project.write_text(json.dumps({**data, option: invalid}))
                    with self.assertRaisesRegex(self.error, "typography.*motion.*depth"):
                        self.load_plan(project, 3, 540, 960)

    def test_bundled_reference_fonts_load_in_renderer(self):
        from reel_reference_fonts import reference_font

        roles = {
            "display": "Archivo Black", "condensed": "Anton", "italic": "Instrument Serif",
            "editorial": "Playfair Display", "sans": "Inter", "geometric": "Montserrat",
            "mono": "Space Mono", "marker": "Permanent Marker",
        }
        frame = Image.new("RGB", (180, 320))
        scene = self.scene(frame, typography="reference")
        for role, family in roles.items():
            with self.subTest(role=role):
                self.assertEqual(scene.typeface(24, role, "bold", "Follow").getname()[0], family)
        self.assertEqual(reference_font("marker", "regular", 24, text="Čuvaj").getname()[0], "Inter")

    def test_motion_blurs_transition_and_preserves_sharp_hold(self):
        from reel_motion import motion_layer

        layer = Image.new("RGBA", (540, 300))
        ImageDraw.Draw(layer).rectangle((92, 64, 200, 142), fill="white")
        original = layer.tobytes()
        moving = motion_layer(layer, "whip", .12, 2, 30)
        self.assertNotEqual(moving.tobytes(), original)
        alpha = moving.getchannel("A").histogram()
        self.assertGreater(sum(alpha[1:255]), 0)
        self.assertEqual(motion_layer(layer, "whip", 1.2, 2, 30).tobytes(), original)
        self.assertEqual(motion_layer(layer, "off", .12, 2, 30).tobytes(), original)
        self.assertEqual(layer.tobytes(), original)

    def test_depth_softens_the_background_and_preserves_the_matte(self):
        frame = Image.new("RGB", (360, 640), "black")
        draw = ImageDraw.Draw(frame)
        for x in range(0, frame.width, 4):
            draw.rectangle((x, 0, x + 1, frame.height), fill="white")
        matte = Image.new("L", frame.size)
        subject = (110, 180, 250, 460)
        ImageDraw.Draw(matte).rectangle(subject, fill=255)

        settled = self.scene(frame, seconds=.8, duration=2, depth=.7, matte=matte).finish()
        self.assertIsNone(ImageChops.difference(settled.crop(subject), frame.crop(subject)).getbbox())
        background = (0, 0, 100, frame.height)
        self.assertIsNotNone(ImageChops.difference(settled.crop(background), frame.crop(background)).getbbox())
        initial = self.scene(frame, seconds=0, duration=2, depth=.7, matte=matte).finish()
        no_matte = self.scene(frame, seconds=.8, duration=2, depth=.7).finish()
        self.assertEqual(initial.tobytes(), frame.tobytes())
        self.assertEqual(no_matte.tobytes(), frame.tobytes())


if __name__ == "__main__":
    unittest.main()
