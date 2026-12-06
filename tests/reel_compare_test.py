"""Verify a true comparison clock, visible source frames, and single-source audio."""

from array import array
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts"


@unittest.skipUnless(Image is not None and shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "Comparison render tests need Pillow, FFmpeg and ffprobe.")
class ReelCompareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        cls.raw, cls.edited = cls.folder / "raw.mp4", cls.folder / "edit.mp4"
        for output, photos, frequency, seconds in (
            (cls.raw, ["red", "blue"], 350, 4), (cls.edited, ["lime"], 950, 3),
        ):
            inputs = [part for color in photos for part in (
                "-f", "lavfi", "-i", f"color={color}:s=180x320:r=30:d={seconds / len(photos)}",
            )]
            graph = ["-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[picture]", "-map", "[picture]"] if len(photos) == 2 else ["-map", "0:v"]
            subprocess.run([
                "ffmpeg", "-v", "error", *inputs, "-f", "lavfi", "-i",
                f"sine=frequency={frequency}:sample_rate=48000:duration={seconds}", *graph,
                "-map", f"{len(photos)}:a", "-c:v", "libx264", "-threads", "2", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", str(output),
            ], check=True, capture_output=True)

    def invoke(self, output, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / "reel_compare.py"), str(self.raw), str(self.edited),
                               str(output), "--width", "360", *args], text=True, capture_output=True)

    def still(self, path, seconds):
        png = subprocess.check_output([
            "ffmpeg", "-v", "error", "-ss", str(seconds), "-i", str(path), "-frames:v", "1",
            "-c:v", "png", "-threads", "1", "-f", "image2pipe", "-",
        ])
        return Image.open(BytesIO(png)).convert("RGB")

    def stream_types(self, path):
        return subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path),
        ], text=True).splitlines()

    def test_timeline_rebuilds_raw_cuts_without_mixing_its_audio(self):
        manifest = self.folder / "timeline.json"
        manifest.write_text(json.dumps({"clips": [
            {"file": self.raw.name, "start": 0.6, "duration": 1},
            {"file": self.raw.name, "start": 2, "duration": 2},
        ]}))
        output = self.folder / "aligned.mp4"
        result = self.invoke(output, "--timeline", str(manifest), "--cta", "See the finished video")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual((data["frames"], data["width"], data["height"], data["audio"]), (90, 360, 640, "edited"))
        self.assertEqual(data["original_spans"], [{"start": 0.6, "frames": 30}, {"start": 2, "frames": 60}])
        first, second = (self.still(output, t) for t in (0.4, 1.4))
        self.assertGreater(first.getpixel((77, 300))[0], 220)
        self.assertGreater(second.getpixel((77, 300))[2], 220)
        self.assertGreater(first.getpixel((243, 300))[1], 220)
        self.assertGreater(second.getpixel((243, 300))[1], 220)
        self.assertEqual(self.stream_types(output), ["video", "audio"])
        pcm = subprocess.check_output([
            "ffmpeg", "-v", "error", "-ss", "0.2", "-i", str(output), "-t", "0.5", "-vn",
            "-ac", "1", "-ar", "8000", "-f", "s16le", "-",
        ])
        samples = array("h", pcm)
        if sys.byteorder != "little":
            samples.byteswap()
        crossings = sum((first >= 0) != (second >= 0) for first, second in zip(samples, samples[1:]))
        self.assertTrue(900 < crossings < 1000, crossings)

    def test_different_lengths_require_verified_alignment_and_silent_mode_works(self):
        output = self.folder / "silent.mp4"
        mismatch = self.invoke(output)
        self.assertNotEqual(mismatch.returncode, 0)
        self.assertIn("do not share a clock or length", mismatch.stderr)
        self.assertFalse(output.exists())
        result = self.invoke(output, "--duration", "1", "--original-in", "2", "--audio", "silent")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["frames"], 30)
        self.assertEqual(self.stream_types(output), ["video"])
