"""Check phrase-driven sound placement and the silent-source render path."""

from array import array
from importlib.util import find_spec
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave


SCRIPTS = (
    Path(__file__).resolve().parents[1]
    / "plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts"
)
sys.path.insert(0, str(SCRIPTS))


def pcm16(data):
    samples = array("h")
    samples.frombytes(data)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


@unittest.skipUnless(find_spec("PIL"), "Install Pillow for the reel presets.")
class StorySoundTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from reel_presets import StudioError, load_project
        from reel_sound_timeline import write_track
        from reel_story_cues import suggest_story_cues

        cls.error = StudioError
        cls.load_project = staticmethod(load_project)
        cls.write_track = staticmethod(write_track)
        cls.suggest = staticmethod(suggest_story_cues)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write_json(self, name, data):
        path = self.folder / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return path

    def test_literal_anchor_and_layer_offsets_align_signed_sound_samples(self):
        transcript = self.write_json("words.json", {"segments": [{"words": [
            {"word": "Čuvaš", "start": .50},
            {"word": "vrijeme!", "start": .69},
            {"word": "cuvas", "start": 1.90},
            {"word": "vrijeme.", "start": 2.05},
        ]}]})
        project = self.write_json("plan.json", {
            "transcript": transcript.name,
            "sfx": [
                {"sound": "notification", "when": "ČUVAŠ VRIJEME", "occurrence": 2,
                 "offset": -.1, "duration": .25},
                {"sound": "click", "at": .30, "gain_db": -12},
            ],
            "layers": [
                {"effect": "orbit", "start": .75, "end": 1.22,
                 "sfx": [{"sound": "crack", "offset": .07}]},
            ],
        })
        _, cues = self.load_project(project, 2.75, 360, 640)
        self.assertEqual([(cue.sound, cue.start) for cue in cues], [
            ("click", .30), ("crack", .82), ("notification", 1.80),
        ])
        track = self.write_track(self.folder / "effects.wav", cues, 2.75)
        with wave.open(str(track)) as file:
            rate = file.getframerate()
            self.assertEqual((file.getnchannels(), file.getsampwidth(), rate), (1, 2, 48000))
            samples = pcm16(file.readframes(file.getnframes()))

        def window(start, end):
            return samples[round(start * rate):round(end * rate)]

        for start, end in [(0, .30), (.44, .82), (1.03, 1.80)]:
            with self.subTest(quiet=(start, end)):
                self.assertTrue(window(start, end))
                self.assertFalse(any(window(start, end)))
        for start, end in [(.30, .40), (.82, .98), (1.80, 2.05)]:
            with self.subTest(cue=(start, end)):
                self.assertLess(min(window(start, end)), -100)
                self.assertGreater(max(window(start, end)), 100)

    def test_story_suggests_spoken_actions_and_skips_negation(self):
        words = []
        for start, phrase in [
            (.8, "javi mi se lik"),
            (4, "nije me nazvao"),
            (7, "otpratio me"),
            (11, "my phone rang"),
            (15, "followed me home"),
        ]:
            words.extend((word, start + i * .15) for i, word in enumerate(phrase.split()))
        suggestions = self.suggest(words, 19)
        self.assertEqual([cue["effect"] for cue in suggestions], [
            "message-typing", "follow-click", "phone-alert",
        ])
        self.assertEqual(suggestions[1]["labels"], ["Pratiš", "Zaprati"])
        project = self.write_json("suggested.json", {"layers": suggestions})
        _, cues = self.load_project(project, 19, 360, 640)
        self.assertEqual([cue.sound for cue in cues], [
            "notification", "keyboard", "crack", "phone-ring",
        ])
        self.assertAlmostEqual(cues[-1].start, 11)
        self.assertTrue(all(-18 <= cue.gain_db <= -8 for cue in cues))

    def test_rejects_malformed_sound_options(self):
        cases = [
            ({"sound": "nonexistent", "at": .3}, "known sound"),
            ({"sound": "click", "at": .3, "when": "hello"}, "single sound anchor"),
            ({"sound": "click", "at": .3, "gain_db": 5}, "gain"),
            ({"sound": "click", "at": .3, "duration": .002}, "duration"),
            ({"sound": "click", "at": -.2}, "inside the clip"),
        ]
        for sound, expected in cases:
            with self.subTest(sound=sound):
                project = self.write_json("malformed.json", {"sfx": [sound]})
                with self.assertRaisesRegex(self.error, expected):
                    self.load_project(project, 2, 360, 640)
        project = self.write_json("layer.json", {"layers": [{
            "effect": "orbit", "start": .5, "end": .8,
            "sfx": [{"sound": "click", "offset": .5}],
        }]})
        with self.assertRaisesRegex(self.error, "inside the layer"):
            self.load_project(project, 2, 360, 640)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is unavailable.")
    def test_silent_source_gets_its_cue_and_full_video_length(self):
        source = self.folder / "silent.mp4"
        target = self.folder / "preview.mp4"
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
            "-i", "testsrc2=size=180x320:rate=24:duration=3.25",
            "-an", "-c:v", "libx264", "-threads", "2", str(source),
        ], check=True, capture_output=True)
        project = self.write_json("audio-only-plan.json", {
            "sfx": [{"sound": "notification", "at": .4, "duration": .24}],
        })
        result = subprocess.run([
            sys.executable, str(SCRIPTS / "reel_presets.py"), "render", str(source),
            str(project), str(target), "--width", "360", "--fps", "24",
        ], check=False, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["layers"], [])

        probe = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
            "-of", "json", str(target),
        ]))
        durations = {stream["codec_type"]: float(stream["duration"]) for stream in probe["streams"]}
        self.assertAlmostEqual(durations["video"], 3.25, delta=1 / 24)
        self.assertAlmostEqual(durations["audio"], 3.25, delta=1 / 24)

        samples = pcm16(subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", str(target), "-map", "0:a:0",
            "-ac", "1", "-ar", "48000", "-f", "s16le", "-",
        ]))
        self.assertGreater(max(samples[19200:30720]), 120)
        self.assertLess(min(samples[19200:30720]), -120)
        self.assertLess(max(map(abs, samples[:16000])), 10)
        self.assertLess(max(map(abs, samples[38400:]), default=0), 10)


if __name__ == "__main__":
    unittest.main()
