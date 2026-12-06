"""Check reusable brand profile defaults and validation."""

import json
from pathlib import Path
import sys
import tempfile
import unittest


SCRIPTS = (
    Path(__file__).resolve().parents[1]
    / "plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts"
)
sys.path.insert(0, str(SCRIPTS))

from reel_brand import Brand, load_brand
from reel_studio import StudioError


class ReelBrandTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.profile = Path(folder.name) / "brand.json"

    def write_profile(self, profile):
        self.profile.write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
        return load_brand(self.profile)

    def test_omitted_preferences_remain_unset(self):
        self.assertEqual(self.write_profile({}), Brand())
        self.assertEqual(load_brand(self.profile).intensity, "balanced")

    def test_preferences_normalize_fonts_and_colors(self):
        brand = self.write_profile({
            "name": "  Studio Čelik ",
            "niche": "Architecture",
            "voice": "Conversational",
            "language": "Montenegrin",
            "colors": {"bg": "#112233", "accent": "#cdefab"},
            "fonts": {"heading": "  Archivo Black ", "italic": "editorial-italic", "caption": "Inter"},
            "intensity": " Bold ",
        })
        self.assertEqual((brand.name, brand.niche), ("Studio Čelik", "Architecture"))
        self.assertEqual((brand.voice, brand.language), ("Conversational", "Montenegrin"))
        self.assertEqual(brand.colors, {"bg": "#112233", "accent": "#CDEFAB"})
        self.assertEqual(brand.fonts, {"heading": "archivo black", "italic": "editorial italic", "caption": "inter"})
        self.assertEqual(brand.intensity, "bold")

    def test_each_bundled_family_can_be_selected(self):
        families = (
            "Anton", "Archivo Black", "Instrument Serif", "Inter", "Montserrat",
            "Permanent Marker", "Playfair Display", "Space Mono",
        )
        for family in families:
            with self.subTest(family=family):
                self.assertEqual(self.write_profile({"fonts": {"heading": family}}).fonts["heading"], family.casefold())

    def test_invalid_profiles_produce_readable_errors(self):
        cases = (
            ([], "JSON object"),
            ({"unknown": True}, "Unknown brand profile field"),
            ({"colors": ["#123456"]}, "must be a JSON object"),
            ({"colors": {"primary": "#123456"}}, "Unknown brand colors key"),
            ({"colors": {"accent": "blue"}}, "#RRGGBB"),
            ({"fonts": {"subtitle": "Inter"}}, "Unknown brand fonts key"),
            ({"fonts": {"body": "/tmp/font.ttf"}}, "bundled family"),
            ({"intensity": "extreme"}, "minimal, balanced, bold"),
            ({"voice": True}, "must be text"),
        )
        for profile, message in cases:
            with self.subTest(profile=profile), self.assertRaisesRegex(StudioError, message):
                self.write_profile(profile)

        self.profile.write_text("{", encoding="utf-8")
        with self.assertRaisesRegex(StudioError, "JSON near line 1"):
            load_brand(self.profile)
        self.profile.unlink()
        with self.assertRaisesRegex(StudioError, "was not found"):
            load_brand(self.profile)


if __name__ == "__main__":
    unittest.main()
