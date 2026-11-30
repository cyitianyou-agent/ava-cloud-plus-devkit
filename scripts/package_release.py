#!/usr/bin/env python3
"""从通过校验的市场生成可复现 ZIP 和 SHA256SUMS，保留隐藏清单。"""

import hashlib
import zipfile
from pathlib import Path

import validate


repoDir = Path(__file__).resolve().parent.parent


def package(root: Path, output: Path) -> None:
    errors = validate.validate(root)
    if errors:
        raise ValueError("; ".join(errors))
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    bundles = {}
    for plugin in sorted((root / "plugins").iterdir()):
        if plugin.is_dir():
            bundles[f"{plugin.name}-{version}.zip"] = plugin
    for client in sorted((root / "clients").iterdir()):
        if client.is_dir():
            bundles[f"ava-cr-reports-{client.name}-{version}.zip"] = client
    bundles[f"ava-cr-reports-skill-{version}.zip"] = root / "plugins/ava-cr-reports/skills"
    # 输出目录只接受不存在或空目录，避免把旧版本混入 Release 附件。
    if output.exists() and any(output.iterdir()):
        raise ValueError("打包输出目录必须为空")
    output.mkdir(parents=True, exist_ok=True)
    for name, folder in bundles.items():
        with zipfile.ZipFile(output / name, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(folder.rglob("*")):
                if path.is_symlink():
                    raise ValueError(f"分发文件不允许符号链接: {path}")
                if path.is_file():
                    info = zipfile.ZipInfo(path.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.external_attr = (0o100755 if path.suffix == ".sh" else 0o100644) << 16
                    archive.writestr(info, path.read_bytes())
    provenance = root / "sources/ava-cr-reports/provenance.json"
    (output / f"ava-cr-reports-provenance-{version}.json").write_bytes(provenance.read_bytes())
    sums = []
    for path in sorted(output.iterdir()):
        sums.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
    (output / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=repoDir / "dist/release")
    args = parser.parse_args()
    package(repoDir, args.output)
