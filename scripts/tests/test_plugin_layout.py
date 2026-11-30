import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
import bump_version
import validate
import cr_distribution
import package_release
from cr_fixture import createSource


class PluginLayoutTests(unittest.TestCase):
    def setUp(self):
        # 每次在临时树中建立最小有效市场，版本测试不得修改真实插件。
        self.tempDir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempDir.name)
        (self.root / ".agents/plugins").mkdir(parents=True)
        (self.root / "VERSION").write_text("0.2.0\n", encoding="utf-8")
        entries = []
        for name, skills in validate.expectedSkills.items():
            pluginRoot = self.root / "plugins" / name
            (pluginRoot / ".codex-plugin").mkdir(parents=True)
            (pluginRoot / "skills").mkdir()
            manifest = {"name": name, "version": "0.2.0", "description": name,
                        "author": {"name": "test"}, "skills": "./skills/",
                        "interface": {"defaultPrompt": ["Use it"]}}
            (pluginRoot / ".codex-plugin/plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
            for skill in skills:
                skillDir = pluginRoot / "skills" / skill
                skillDir.mkdir()
                (skillDir / "SKILL.md").write_text(f"---\nname: {skill}\ndescription: test\n---\n", encoding="utf-8")
            entries.append({"name": name, "source": {"source": "local", "path": f"./plugins/{name}"},
                            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                            "category": "Developer Tools"})
        (self.root / ".agents/plugins/marketplace.json").write_text(json.dumps({"name": "ava-cloud-plus-devkit", "plugins": entries}), encoding="utf-8")
        workspacePath = Path("marketplaces/ava-cr-workspace/.agents/plugins/marketplace.json")
        (self.root / workspacePath).parent.mkdir(parents=True)
        shutil.copyfile(Path(__file__).resolve().parents[2] / workspacePath, self.root / workspacePath)
        # 第三插件由虚构交接包导入，验证生产相同的来源和宿主一致性门禁。
        shutil.rmtree(self.root / "plugins/ava-cr-reports")
        cr_distribution.importSource(self.root, createSource(self.root))

    def tearDown(self):
        self.tempDir.cleanup()

    def test_valid_structure_and_multi_manifest_bump(self):
        self.assertEqual(validate.validate(self.root), [])
        bump_version.bumpVersion(self.root, "0.3.0")
        self.assertEqual((self.root / "VERSION").read_text(encoding="utf-8").strip(), "0.3.0")
        for name in validate.expectedSkills:
            manifest = json.loads((self.root / "plugins" / name / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["version"], "0.3.0")
        self.assertEqual(validate.validate(self.root), [])

    def test_release_is_reproducible_and_keeps_hidden_manifests(self):
        import zipfile
        first = self.root / "dist/first"
        second = self.root / "dist/second"
        package_release.package(self.root, first)
        package_release.package(self.root, second)
        self.assertEqual({path.name: path.read_bytes() for path in first.iterdir()},
                         {path.name: path.read_bytes() for path in second.iterdir()})
        with zipfile.ZipFile(first / "ava-cr-reports-0.2.0.zip") as archive:
            self.assertIn(".mcp.json", archive.namelist())
            self.assertIn(".codex-plugin/plugin.json", archive.namelist())
            self.assertNotIn(".app.json", archive.namelist())
        with zipfile.ZipFile(first / "ava-cr-reports-codex-standalone-0.2.0.zip") as archive:
            self.assertIn(".agents/plugins/marketplace.json", archive.namelist())
            self.assertIn("plugins/ava-cr-reports/mcp.json", archive.namelist())
        with self.assertRaises(ValueError):
            package_release.package(self.root, first)

    def test_wrong_path_duplicate_and_missing_entry_rejected(self):
        marketplacePath = self.root / ".agents/plugins/marketplace.json"
        marketplace = json.loads(marketplacePath.read_text(encoding="utf-8"))
        marketplace["plugins"] = [marketplace["plugins"][0], marketplace["plugins"][0]]
        marketplace["plugins"][0]["source"]["path"] = "./plugins/wrong"
        marketplacePath.write_text(json.dumps(marketplace), encoding="utf-8")
        errors = validate.validate(self.root)
        self.assertTrue(any("重复" in error for error in errors))
        self.assertTrue(any("source" in error for error in errors))
        self.assertTrue(any("缺少插件" in error for error in errors))

    def test_workspace_market_rejects_extra_plugin_or_standalone_source(self):
        path = self.root / "marketplaces/ava-cr-workspace/.agents/plugins/marketplace.json"
        original = path.read_bytes()
        for case in ("extra", "standalone"):
            with self.subTest(case=case):
                market = json.loads(original)
                if case == "extra":
                    market["plugins"].append({"name": "ava-cloud-plus-devkit"})
                else:
                    market["plugins"][0]["source"]["path"] = "./clients/codex-standalone/plugins/ava-cr-reports"
                path.write_text(json.dumps(market), encoding="utf-8")
                self.assertTrue(any("工作区子市场" in error for error in validate.validate(self.root)))

    def test_cross_plugin_link_rejected_even_when_target_exists(self):
        # 必须区分缺文件与越界：这里被引用的另一个插件文件确实存在。
        skill = self.root / "plugins/ava-cloud-plus-devkit/skills/delivering-ava-cloud-plus-feature/SKILL.md"
        target = self.root / "plugins/crystal-reports-to-jasper/skills/converting-crystal-reports-to-jasper/SKILL.md"
        self.assertTrue(target.exists())
        skill.write_text(skill.read_text(encoding="utf-8") + "[外部](../../../crystal-reports-to-jasper/skills/converting-crystal-reports-to-jasper/SKILL.md)\n", encoding="utf-8")
        self.assertTrue(any("逃出插件边界" in error for error in validate.validate(self.root)))

    def test_wrong_skill_and_version_rejected(self):
        wrong = self.root / "plugins/crystal-reports-to-jasper/skills/wrong"
        wrong.mkdir()
        (wrong / "SKILL.md").write_text("---\nname: wrong\ndescription: test\n---\n", encoding="utf-8")
        manifestPath = self.root / "plugins/ava-cloud-plus-devkit/.codex-plugin/plugin.json"
        manifest = json.loads(manifestPath.read_text(encoding="utf-8"))
        manifest["version"] = "0.9.0"
        manifestPath.write_text(json.dumps(manifest), encoding="utf-8")
        errors = validate.validate(self.root)
        self.assertTrue(any("未登记 Skill" in error for error in errors))
        self.assertTrue(any("VERSION" in error for error in errors))

    def test_bump_failure_does_not_half_write(self):
        bad = self.root / "plugins/crystal-reports-to-jasper/.codex-plugin/plugin.json"
        bad.write_text("{broken", encoding="utf-8")
        coreFile = self.root / "plugins/ava-cloud-plus-devkit/.codex-plugin/plugin.json"
        before = coreFile.read_bytes()
        with self.assertRaises(ValueError):
            bump_version.bumpVersion(self.root, "0.3.0")
        self.assertEqual((self.root / "VERSION").read_text(encoding="utf-8"), "0.2.0\n")
        self.assertEqual(coreFile.read_bytes(), before)

    def test_missing_plugin_prevents_version_update(self):
        # 遗漏一个合法插件时，也不能先升级剩余插件和根 VERSION。
        marketFile = self.root / ".agents/plugins/marketplace.json"
        market = json.loads(marketFile.read_text(encoding="utf-8"))
        market["plugins"].pop()
        marketFile.write_text(json.dumps(market), encoding="utf-8")
        versionFiles = [self.root / "VERSION"]
        versionFiles.extend(self.root.glob("plugins/*/.codex-plugin/plugin.json"))
        before = {path: path.read_bytes() for path in versionFiles}
        with self.assertRaises(ValueError):
            bump_version.bumpVersion(self.root, "0.3.0")
        self.assertEqual({path: path.read_bytes() for path in versionFiles}, before)

    def test_sibling_skill_link_is_valid(self):
        # 纵向 Skill 按需路由同插件横向规范，是允许的独立打包内引用。
        skillFile = self.root / "plugins/ava-cloud-plus-devkit/skills/implementing-ava-cloud-business-object/SKILL.md"
        content = skillFile.read_text(encoding="utf-8")
        content += "[后端](../ava-cloud-plus-backend-development/SKILL.md)\n"
        skillFile.write_text(content, encoding="utf-8")
        self.assertEqual(validate.validate(self.root), [])

    def test_unregistered_plugin_directory_is_rejected(self):
        (self.root / "plugins/unregistered").mkdir()
        self.assertNotEqual(validate.validate(self.root), [])

    def test_malformed_marketplace_types_are_rejected(self):
        marketplacePath = self.root / ".agents/plugins/marketplace.json"
        marketplace = json.loads(marketplacePath.read_text(encoding="utf-8"))
        marketplace["plugins"][0]["name"] = []
        marketplace["plugins"][1]["source"]["path"] = []
        marketplace["plugins"][0]["policy"] = "bad"
        marketplacePath.write_text(json.dumps(marketplace), encoding="utf-8")
        errors = validate.validate(self.root)
        self.assertGreaterEqual(len(errors), 3)


if __name__ == "__main__":
    unittest.main()
