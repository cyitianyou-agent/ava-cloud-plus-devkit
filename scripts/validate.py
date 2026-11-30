#!/usr/bin/env python3
"""Validate the repository's Codex plugin, marketplace, version, and Skill layout."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


repoDir = Path(__file__).resolve().parent.parent
versionPattern = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
linkPattern = re.compile(r"\[[^\]]+\]\((?!https?://|#)([^)]+)\)")
sourcePattern = re.compile(r"(?:[A-Za-z]:\\|/Users/|/home/|customeSkills|\.codex[/\\]skills)", re.IGNORECASE)
expectedSkills = {
    "ava-cloud-plus-devkit": {
        "delivering-ava-cloud-plus-feature",
        "generating-ava-cloud-business-objects",
        "generating-ava-cloud-code",
        "ava-cloud-plus-backend-development",
        "ava-cloud-plus-frontend-development",
        "evolving-ava-cloud-plus-database",
        "verifying-ava-cloud-plus-feature",
        "implementing-ava-cloud-business-object",
    },
    "crystal-reports-to-jasper": {"converting-crystal-reports-to-jasper"},
    "ava-cr-reports": {"ava-cr-reports"},
}


def loadJson(path: Path, root: Path = repoDir) -> dict:
    """Load JSON with a useful path in any parse error."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"缺少文件: {path.relative_to(root)}") from None
    except json.JSONDecodeError as error:
        raise ValueError(f"JSON 无效: {path.relative_to(root)}: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"JSON 顶层必须是对象: {path.relative_to(root)}")
    return value


def readFrontmatter(path: Path, root: Path = repoDir) -> dict[str, str]:
    """Read the simple scalar frontmatter required by Codex Skill files."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"缺少 YAML frontmatter: {path.relative_to(root)}")
    try:
        endIndex = lines.index("---", 1)
    except ValueError:
        raise ValueError(f"frontmatter 未闭合: {path.relative_to(root)}") from None
    values: dict[str, str] = {}
    for line in lines[1:endIndex]:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def isInside(path: Path, parent: Path) -> bool:
    """判断解析后的路径是否仍在插件目录中，防止跨插件引用。"""
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def validateManifest(pluginRoot: Path, pluginName: str, root: Path, savedVersion: str, errors: list[str]) -> None:
    """校验单个插件 manifest 的元数据和统一版本。"""
    manifestPath = pluginRoot / ".codex-plugin" / "plugin.json"
    try:
        plugin = loadJson(manifestPath, root)
    except ValueError as error:
        errors.append(str(error))
        return
    for key in ["name", "version", "description", "author", "skills", "interface"]:
        if not plugin.get(key):
            errors.append(f"{manifestPath.relative_to(root)} 缺少必填字段: {key}")
    if plugin.get("name") != pluginName:
        errors.append(f"插件名不一致: {manifestPath.relative_to(root)} != {pluginName}")
    version = plugin.get("version", "")
    if not isinstance(version, str) or not versionPattern.fullmatch(version):
        errors.append(f"{manifestPath.relative_to(root)} version 不是严格语义化版本: {version}")
    if version != savedVersion:
        errors.append(f"VERSION ({savedVersion}) 与 {manifestPath.relative_to(root)} ({version}) 不一致")
    if plugin.get("skills") != "./skills/":
        errors.append(f"{manifestPath.relative_to(root)} skills 必须指向 ./skills/")
    interface = plugin.get("interface")
    defaultPrompt = interface.get("defaultPrompt") if isinstance(interface, dict) else None
    if not isinstance(defaultPrompt, list) or not 1 <= len(defaultPrompt) <= 3:
        errors.append(f"{manifestPath.relative_to(root)} interface.defaultPrompt 必须是包含 1-3 项的数组")


def validateSkills(pluginRoot: Path, pluginName: str, root: Path, errors: list[str]) -> None:
    """Check Skill identity, local links, portability, and accidental placeholders."""
    skillsDir = pluginRoot / "skills"
    if not skillsDir.is_dir():
        errors.append(f"缺少 skills 目录: {skillsDir.relative_to(root)}")
        return
    skillDirs = sorted(path for path in skillsDir.iterdir() if path.is_dir())
    actualSkills = {path.name for path in skillDirs}
    expected = expectedSkills.get(pluginName, set())
    missingSkills = sorted(expected.difference(actualSkills))
    unexpectedSkills = sorted(actualSkills.difference(expected))
    if missingSkills:
        errors.append(f"缺少 Skill: {', '.join(missingSkills)}")
    if unexpectedSkills:
        errors.append(f"存在未登记 Skill: {', '.join(unexpectedSkills)}")
    for skillDir in skillDirs:
        skillFile = skillDir / "SKILL.md"
        if not skillFile.is_file():
            errors.append(f"缺少 {skillDir.relative_to(root)}/SKILL.md")
            continue
        try:
            metadata = readFrontmatter(skillFile, root)
        except ValueError as error:
            errors.append(str(error))
            continue
        if metadata.get("name") != skillDir.name:
            errors.append(f"Skill 名称不一致: {skillDir.relative_to(root)} != {metadata.get('name')}")
        if not metadata.get("description"):
            errors.append(f"Skill 缺少 description: {skillDir.relative_to(root)}")
        for filePath in skillDir.rglob("*"):
            if not filePath.is_file() or filePath.suffix.lower() not in {".md", ".yaml", ".yml", ".xml", ".jrxml"}:
                continue
            text = filePath.read_text(encoding="utf-8")
            if "[TODO:" in text or "FIXME" in text:
                errors.append(f"存在未完成占位符: {filePath.relative_to(root)}")
            if sourcePattern.search(text):
                errors.append(f"存在本机绝对路径或源目录引用: {filePath.relative_to(root)}")
            if filePath.suffix.lower() == ".md":
                for target in linkPattern.findall(text):
                    cleanTarget = target.split("#", 1)[0]
                    if not cleanTarget:
                        continue
                    resolved = (filePath.parent / cleanTarget).resolve()
                    if not isInside(resolved, pluginRoot.resolve()):
                        errors.append(f"相对链接逃出插件边界: {filePath.relative_to(root)} -> {target}")
                    elif not resolved.exists():
                        errors.append(f"无效相对链接: {filePath.relative_to(root)} -> {target}")


def validate(root: Path = repoDir) -> list[str]:
    """返回所有错误，供 CLI 和隔离临时目录测试共同使用。"""
    root = root.resolve()
    errors: list[str] = []
    marketPath = root / ".agents" / "plugins" / "marketplace.json"
    versionPath = root / "VERSION"
    try:
        marketplace = loadJson(marketPath, root)
    except ValueError as error:
        return [str(error)]
    if marketplace.get("name") != "ava-cloud-plus-devkit":
        errors.append("marketplace name 必须是 ava-cloud-plus-devkit")
    plugins = marketplace.get("plugins")
    if not isinstance(plugins, list) or len(plugins) != len(expectedSkills):
        errors.append("marketplace 插件数量与已登记插件不一致")
        plugins = plugins if isinstance(plugins, list) else []
    savedVersion = versionPath.read_text(encoding="utf-8").strip() if versionPath.exists() else ""
    if not versionPattern.fullmatch(savedVersion):
        errors.append(f"VERSION 不是严格语义化版本: {savedVersion}")
    seenNames: set[str] = set()
    seenPaths: set[str] = set()
    registeredNames: set[str] = set()
    for entry in plugins:
        if not isinstance(entry, dict):
            errors.append("marketplace 插件条目必须是对象")
            continue
        policyValue = entry.get("policy", {})
        if not isinstance(policyValue, dict):
            errors.append("marketplace policy 类型无效")
        name = entry.get("name")
        source = entry.get("source")
        sourcePath = source.get("path") if isinstance(source, dict) else None
        if not isinstance(name, str) or not isinstance(source, dict) or not isinstance(sourcePath, str):
            errors.append(f"marketplace 插件 name/source/path 类型无效: {name}")
            continue
        if name in seenNames:
            errors.append(f"marketplace 存在重复插件: {name}")
        if sourcePath in seenPaths:
            errors.append(f"marketplace 存在重复插件路径: {sourcePath}")
        seenNames.add(name)
        seenPaths.add(sourcePath)
        if name not in expectedSkills:
            errors.append(f"marketplace 存在未登记插件: {name}")
            continue
        registeredNames.add(name)
        expectedPath = f"./plugins/{name}"
        if source != {"source": "local", "path": expectedPath}:
            errors.append(f"marketplace 插件 {name} 的 source 必须是 {expectedPath}")
            continue
        pluginRoot = (root / sourcePath).resolve()
        if not isInside(pluginRoot, root.resolve()):
            errors.append(f"插件路径逃出仓库边界: {sourcePath}")
            continue
        validateManifest(pluginRoot, name, root, savedVersion, errors)
        validateSkills(pluginRoot, name, root, errors)
        policy = policyValue
        if not isinstance(policy, dict):
            continue
        if policy.get("installation") != "AVAILABLE" or policy.get("authentication") != "ON_INSTALL":
            errors.append(f"marketplace policy 必须保持 AVAILABLE / ON_INSTALL: {name}")
        if entry.get("category") != "Developer Tools":
            errors.append(f"marketplace category 必须是 Developer Tools: {name}")
    for missingName in sorted(set(expectedSkills).difference(registeredNames)):
        errors.append(f"marketplace 缺少插件: {missingName}")
    for oldPath in [root / ".codex-plugin", root / "skills"]:
        if oldPath.exists():
            errors.append(f"根目录禁止保留旧插件布局: {oldPath.relative_to(root)}")
    pluginsRoot = root / "plugins"
    if pluginsRoot.is_dir():
        actualPlugins = {path.name for path in pluginsRoot.iterdir() if path.is_dir()}
        unexpectedPlugins = sorted(actualPlugins.difference(expectedSkills))
        if unexpectedPlugins:
            errors.append(f"存在未登记插件目录: {', '.join(unexpectedPlugins)}")
    # 工作区只导入此索引中的一项，并从主分支同步已有的应用绑定版。
    workspacePath = root / "marketplaces/ava-cr-workspace/.agents/plugins/marketplace.json"
    try:
        workspace = loadJson(workspacePath, root)
        entries = workspace.get("plugins")
        expectedSource = {
            "source": "git-subdir",
            "url": "https://github.com/cyitianyou-agent/ava-cloud-plus-devkit.git",
            "path": "./plugins/ava-cr-reports",
            "ref": "main",
        }
        if workspace.get("name") != "ava-cr-workspace" or not isinstance(entries, list) or len(entries) != 1:
            errors.append("AVA CR 工作区子市场必须使用独立名称且只登记一个插件")
        elif not isinstance(entries[0], dict) or entries[0].get("name") != "ava-cr-reports" or entries[0].get("source") != expectedSource:
            errors.append("AVA CR 工作区子市场必须引用 main 分支上的现有工作区插件")
    except ValueError as error:
        errors.append(str(error))
    if (root / "plugins/ava-cr-reports").exists():
        import cr_distribution
        errors.extend(cr_distribution.validateDistribution(root))
    return errors


def main() -> int:
    """运行全部检查并返回 CI 状态码。"""
    errors = validate()
    if errors:
        print("Validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Validation passed: marketplace, plugins, versions, and Skill boundaries are consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
