import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
import cr_distribution as distribution
from cr_fixture import createArchive


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.tempDir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempDir.cleanup)
        self.root = Path(self.tempDir.name)
        (self.root / "VERSION").write_text("0.3.0", encoding="utf-8")
        self.archive = createArchive(self.root)

    def test_import_and_drift(self):
        distribution.importSource(self.root, self.archive)
        self.assertEqual(distribution.validateDistribution(self.root), [])
        workspace = self.root / "plugins/ava-cr-reports"
        self.assertTrue((workspace / ".app.json").exists())
        self.assertFalse((workspace / ".mcp.json").exists())
        (workspace / "skills/ava-cr-reports/SKILL.md").write_text("manual edit", encoding="utf-8")
        self.assertTrue(distribution.validateDistribution(self.root))
        with self.assertRaises(ValueError):
            distribution.importSource(self.root, self.archive)

    def test_reject_zip_traversal_before_writes(self):
        with zipfile.ZipFile(self.archive, "a") as archive:
            archive.writestr("../outside.txt", "unsafe")
        with self.assertRaises(ValueError):
            distribution.importSource(self.root, self.archive)
        self.assertFalse((self.root / "plugins").exists())

    def test_reject_unlisted_file(self):
        with zipfile.ZipFile(self.archive, "a") as archive:
            archive.writestr("extra.txt", "unlisted")
        with self.assertRaises(ValueError):
            distribution.readArchive(self.archive)

    def test_reject_symlink_and_case_collision(self):
        info = zipfile.ZipInfo("templates/cursor/link")
        info.create_system = 3
        info.external_attr = 0o120777 << 16
        with zipfile.ZipFile(self.archive, "a") as archive:
            archive.writestr(info, "../../outside")
        with self.assertRaises(ValueError):
            distribution.readArchive(self.archive)
        self.archive = createArchive(self.root)
        with zipfile.ZipFile(self.archive, "a") as archive:
            archive.writestr("skills/ava-cr-reports/skill.md", "duplicate")
        with self.assertRaises(ValueError):
            distribution.readArchive(self.archive)

    def test_reject_wrong_hash_and_unknown_version_field(self):
        manifest, files = distribution.readArchive(self.archive)
        files["skills/ava-cr-reports/SKILL.md"] += b"changed"
        with self.assertRaises(ValueError):
            distribution.verifySource(manifest, files)
        manifest, files = distribution.readArchive(self.archive)
        files["templates/cursor/unknown.json"] = distribution.token.encode()
        with self.assertRaises(ValueError):
            distribution.render(self.root, files, "0.3.0")

    def test_reimport_removes_only_previous_managed_files(self):
        distribution.importSource(self.root, self.archive)
        distribution.importSource(self.root, self.archive)
        self.assertEqual(distribution.validateDistribution(self.root), [])


if __name__ == "__main__":
    unittest.main()
