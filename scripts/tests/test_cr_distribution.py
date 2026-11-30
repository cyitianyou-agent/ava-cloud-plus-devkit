import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
import cr_distribution as distribution
from cr_fixture import createSource


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.tempDir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempDir.cleanup)
        self.root = Path(self.tempDir.name)
        (self.root / "VERSION").write_text("0.3.0", encoding="utf-8")
        self.source = createSource(self.root)

    def test_import_and_drift(self):
        distribution.importSource(self.root, self.source)
        self.assertEqual(distribution.validateDistribution(self.root), [])
        plugin = self.root / "plugins/ava-cr-reports"
        self.assertTrue((plugin / "mcp.json").exists())
        self.assertFalse((plugin / ".app.json").exists())
        (plugin / "skills/ava-cr-reports/SKILL.md").write_text("manual edit", encoding="utf-8")
        self.assertTrue(distribution.validateDistribution(self.root))
        with self.assertRaises(ValueError):
            distribution.importSource(self.root, self.source)

    def test_reject_manifest_traversal_before_writes(self):
        path = self.source / "source-manifest.json"
        manifest = json.loads(path.read_bytes())
        manifest["files"][0]["path"] = "../outside.txt"
        path.write_bytes(distribution.encodeJson(manifest))
        with self.assertRaises(ValueError):
            distribution.importSource(self.root, self.source)
        self.assertFalse((self.root / "plugins").exists())

    def test_reject_unlisted_file(self):
        (self.source / "extra.txt").write_bytes(b"unlisted")
        with self.assertRaises(ValueError):
            distribution.readSource(self.source)

    def test_reject_source_symlink(self):
        try:
            (self.source / "templates/cursor/link").symlink_to(self.root, target_is_directory=True)
        except (OSError, NotImplementedError) as error:
            self.skipTest(str(error))
        with self.assertRaises(ValueError):
            distribution.readSource(self.source)

    def test_reject_wrong_hash_and_unknown_version_field(self):
        manifest, files = distribution.readSource(self.source)
        files["skills/ava-cr-reports/SKILL.md"] += b"changed"
        with self.assertRaises(ValueError):
            distribution.verifySource(manifest, files)
        manifest, files = distribution.readSource(self.source)
        files["templates/cursor/unknown.json"] = distribution.token.encode()
        with self.assertRaises(ValueError):
            distribution.render(self.root, files, "0.3.0")

    def test_migrates_legacy_provenance_and_rejects_digest_drift(self):
        distribution.importSource(self.root, self.source)
        path = self.root / distribution.sourceDir / "provenance.json"
        record = json.loads(path.read_bytes())
        expected = record.pop("sourceTreeSha256")
        record["sourceZipSha256"] = "a" * 64
        path.write_bytes(distribution.encodeJson(record))
        distribution.importSource(self.root, self.source)
        self.assertEqual(distribution.validateDistribution(self.root), [])
        record = json.loads(path.read_bytes())
        self.assertEqual(record["sourceTreeSha256"], expected)
        self.assertNotIn("sourceZipSha256", record)
        record["sourceTreeSha256"] = "0" * 64
        path.write_bytes(distribution.encodeJson(record))
        self.assertTrue(distribution.validateDistribution(self.root))

    def test_removes_previously_managed_app_and_duplicate_market(self):
        distribution.importSource(self.root, self.source)
        recordPath = self.root / distribution.sourceDir / "provenance.json"
        record = json.loads(recordPath.read_bytes())
        oldPaths = ("plugins/ava-cr-reports/.app.json",
                    "plugins/ava-cr-reports/.codex-plugin/plugin.json",
                    "sources/ava-cr-reports/templates/openai-workspace/.app.json",
                    "clients/codex-standalone/.agents/plugins/marketplace.json")
        for name in oldPaths:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"{}")
            record["managedFiles"][name] = distribution.digest(b"{}")
        recordPath.write_bytes(distribution.encodeJson(record))
        distribution.importSource(self.root, self.source)
        self.assertTrue(all(not (self.root / name).exists() for name in oldPaths))
        self.assertEqual(distribution.validateDistribution(self.root), [])


if __name__ == "__main__":
    unittest.main()
