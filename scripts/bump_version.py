#!/usr/bin/env python3
"""Update the repository version in every authoritative version file."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import validate as validator


versionPattern = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
repoDir = Path(__file__).resolve().parent.parent
marketFile = repoDir / ".agents" / "plugins" / "marketplace.json"


def parseArgs() -> argparse.Namespace:
    """Accept only a strict stable semantic version to keep releases predictable."""
    parser = argparse.ArgumentParser(description="Update VERSION and every registered Codex plugin manifest.")
    parser.add_argument("version", help="New semantic version, for example 0.3.0")
    args = parser.parse_args()
    if not versionPattern.fullmatch(args.version):
        parser.error("version must use MAJOR.MINOR.PATCH without a prefix or suffix")
    return args


def collectFiles(root: Path) -> tuple[Path, list[Path]]:
    """在已通过市场校验的树中收集全部 manifest，写入前确认输入可读。"""
    marketplace = json.loads((root / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8"))
    entries = marketplace.get("plugins")
    if not isinstance(entries, list) or not entries:
        raise ValueError("marketplace.plugins 必须是非空数组")
    manifestFiles: list[Path] = []
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("source"), dict):
            raise ValueError("marketplace 插件条目或 source 无效")
        sourcePath = entry["source"].get("path")
        if not isinstance(sourcePath, str) or not sourcePath.startswith("./plugins/"):
            raise ValueError(f"插件 source.path 无效: {sourcePath}")
        if sourcePath == "./plugins/ava-cr-reports":
            # 标准根清单由 versionOutputs 从来源模板统一渲染。
            continue
        manifestPath = (root / sourcePath / ".codex-plugin" / "plugin.json").resolve()
        try:
            manifestPath.relative_to(root.resolve())
        except ValueError:
            raise ValueError(f"插件 source.path 逃出仓库边界: {sourcePath}") from None
        if not manifestPath.is_file():
            raise ValueError(f"缺少插件 manifest: {manifestPath.relative_to(root)}")
        json.loads(manifestPath.read_text(encoding="utf-8"))
        manifestFiles.append(manifestPath)
    return root / "VERSION", manifestFiles


def bumpVersion(root: Path, version: str) -> None:
    """先验证并序列化所有输入再写入；不承诺跨文件写入具有事务原子性。"""
    root = root.resolve()
    if not versionPattern.fullmatch(version):
        raise ValueError("version must use MAJOR.MINOR.PATCH without a prefix or suffix")
    errors = validator.validate(root)
    if errors:
        raise ValueError("无法更新无效插件树: " + "; ".join(errors))
    versionPath, manifestFiles = collectFiles(root)
    versionPath.read_text(encoding="utf-8")
    serialized: dict[Path, str | bytes] = {}
    for manifestPath in manifestFiles:
        manifest = json.loads(manifestPath.read_text(encoding="utf-8"))
        manifest["version"] = version
        serialized[manifestPath] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    serialized[versionPath] = version + "\n"
    # CR 各宿主清单必须从来源模板同步渲染，不能只修改主插件版本。
    import cr_distribution
    distribution = cr_distribution.versionOutputs(root, version)
    for path, data in distribution.items():
        serialized[root / path] = data
    for path, content in serialized.items():
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))


def main() -> None:
    """读取并校验所有输入后，再统一写入 VERSION 和每个 manifest。"""
    args = parseArgs()
    bumpVersion(repoDir, args.version)
    count = len(json.loads(marketFile.read_text(encoding="utf-8"))["plugins"])
    print(f"Updated {count} plugin versions to {args.version}.")
    print("Remember to update CHANGELOG.md before tagging the release.")


if __name__ == "__main__":
    main()
