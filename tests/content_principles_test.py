"""Offline checks for the independently installed writing companion."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugins/instagram-agent-codex/skills"
COMPANION = SKILLS / "lehari-content-principles"
INSTALLER = COMPANION / "scripts/install_upstream.py"
spec = importlib.util.spec_from_file_location("content_installer", INSTALLER)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ContentCompanionTests(unittest.TestCase):
    def test_pinned_public_source(self):
        self.assertEqual(module.URL, "https://github.com/aiwithremy/content-principles.git")
        self.assertRegex(module.REVISION, r"^[0-9a-f]{40}$")
        self.assertEqual(set(module.FILES), {"README.md", "content-principles/SKILL.md"})
        self.assertTrue(all(len(v) == 64 for v in module.FILES.values()))

    def test_verified_install_and_no_overwrite(self):
        data = {"README.md": b"test README", "content-principles/SKILL.md": b"test skill"}
        checksums = {name: hashlib.sha256(value).hexdigest() for name, value in data.items()}
        with tempfile.TemporaryDirectory() as tmp, patch.object(module, "FILES", checksums), patch.object(module, "fetch", return_value=data) as fetch:
            dest = Path(tmp).resolve() / module.DIRECTORY
            self.assertEqual(module.state(dest)["status"], "not-installed")
            module.install(dest)
            self.assertEqual(module.state(dest)["status"], "verified")
            self.assertEqual((dest / "README.md").read_bytes(), data["README.md"])
            module.install(dest)
            fetch.assert_called_once()
            (dest / "README.md").write_text("user change")
            self.assertEqual(module.state(dest)["status"], "unverified")
            with self.assertRaises(ValueError):
                module.install(dest)
            self.assertEqual((dest / "README.md").read_text(), "user change")

    def test_failed_validation_leaves_no_install(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(module, "fetch", return_value={"README.md": b"bad"}):
            dest = Path(tmp).resolve() / module.DIRECTORY
            with self.assertRaises(ValueError):
                module.install(dest)
            self.assertFalse(dest.exists())

    def test_bundled_bridge_and_standalone_zip(self):
        main = (SKILLS / "lehari-instagram-growth/SKILL.md").read_text()
        self.assertIn("../lehari-content-principles/SKILL.md", main)
        shared = (SKILLS / "ig-reel/references/workspace.md").read_text()
        self.assertIn("../../lehari-content-principles/SKILL.md", shared)
        self.assertIn("lehari-content-principles", (ROOT / "README.md").read_text())
        with zipfile.ZipFile(ROOT / "downloads/LeHari-IG-ChatGPT-1.7.zip") as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn(b"1.7.1", archive.read("lehari-ig/SKILL.md"))
            self.assertIn(b"references/content-companion.md", archive.read("lehari-ig/SKILL.md"))
            self.assertEqual(archive.read("lehari-ig/scripts/install_upstream.py"), INSTALLER.read_bytes())
            self.assertEqual(archive.read("lehari-ig/references/content-companion.md"), (COMPANION / "references/content-companion.md").read_bytes())
            self.assertFalse(any("content-principles/SKILL.md" in name for name in archive.namelist()))


if __name__ == "__main__":
    unittest.main()
