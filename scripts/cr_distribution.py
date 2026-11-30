#!/usr/bin/env python3
"""从可核验的 CR 来源目录生成各宿主的独立分发目录。"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit


repoDir = Path(__file__).resolve().parent.parent
hosts = ("openai-workspace", "codex-standalone", "claude-code", "workbuddy", "cursor")
remoteHosts = hosts[1:]
sourceDir = Path("sources/ava-cr-reports")
token = "__MARKETPLACE_VERSION__"
versionFields = {
    ".codex-plugin/plugin.json": ("version",),
    ".claude-plugin/plugin.json": ("version",),
    ".workbuddy-plugin/plugin.json": ("version",),
    ".cursor-plugin/plugin.json": ("version",),
    "package.json": ("version",),
    "plugin.json": ("version",),
}


def encodeJson(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safePath(value: str) -> str:
    """只接受可安全用于各宿主的相对路径。"""
    if not isinstance(value, str) or not value or any(char in value for char in '\\:<>"|?*') or any(ord(char) < 32 for char in value):
        raise ValueError(f"不安全路径: {value!r}")
    parts = value.split("/")
    reserved = {"CON", "PRN", "AUX", "NUL"}
    reserved.update(f"COM{index}" for index in range(1, 10))
    reserved.update(f"LPT{index}" for index in range(1, 10))
    if any(part in {"", ".", ".."} or part.endswith((".", " "))
           or part.split(".")[0].upper() in reserved for part in parts):
        raise ValueError(f"不安全路径: {value}")
    if PurePosixPath(value).is_absolute():
        raise ValueError(f"绝对路径: {value}")
    return value


def verifySource(manifest: dict, files: dict[str, bytes]) -> None:
    """核对可信主仓交接目录的完整内容与清单。"""
    if not isinstance(manifest, dict) or manifest.get("formatVersion") != 1 or manifest.get("name") != "ava-cr-reports":
        raise ValueError("不支持的来源清单")
    for key in ("sourceCommit", "platformVersion", "skillVersion", "catalogRevision", "toolInputsSha256"):
        if not isinstance(manifest.get(key), str) or not manifest[key].strip():
            raise ValueError(f"来源缺少 {key}")
    if not re.fullmatch(r"[a-fA-F0-9]{40,64}", manifest["sourceCommit"]):
        raise ValueError("sourceCommit 必须是完整提交摘要")
    if not re.fullmatch(r"[a-fA-F0-9]{64}", manifest["toolInputsSha256"]):
        raise ValueError("toolInputsSha256 无效")
    rows = manifest.get("files")
    if not isinstance(rows, list) or not rows:
        raise ValueError("来源 files 必须非空")
    declared = {}
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("来源文件条目无效")
        path = safePath(row.get("path"))
        if path.casefold() in seen or path == "source-manifest.json":
            raise ValueError(f"来源文件重复或清单自引用: {path}")
        seen.add(path.casefold())
        declared[path] = row
    if set(declared) != set(files):
        raise ValueError("目录文件与来源清单不完全一致")
    for path, data in files.items():
        row = declared[path]
        if type(row.get("size")) is not int or row["size"] != len(data) or row.get("sha256") != digest(data):
            raise ValueError(f"来源内容摘要不符: {path}")
        if path.endswith(".sh") and b"\r" in data:
            raise ValueError(f"Shell 脚本必须保持 LF: {path}")
        if not (path.startswith("skills/ava-cr-reports/") or any(path.startswith(f"templates/{host}/") for host in hosts)):
            raise ValueError(f"来源包含未约定目录: {path}")
        if any(parent.as_posix().casefold() in seen for parent in PurePosixPath(path).parents if parent.as_posix() != "."):
            raise ValueError(f"来源文件与目录路径冲突: {path}")
    if "skills/ava-cr-reports/SKILL.md" not in files:
        raise ValueError("缺少 ava-cr-reports Skill")
    for host in hosts:
        if not any(path.startswith(f"templates/{host}/") for path in files):
            raise ValueError(f"缺少宿主模板: {host}")


def sourceTreeDigest(manifest: dict) -> str:
    """对按路径排序的清单求摘要，忽略原始 JSON 的空白和字段顺序。"""
    rows = [{key: row[key] for key in ("path", "size", "sha256")} for row in manifest["files"]]
    rows.sort(key=lambda row: row["path"])
    canonical = json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return digest(canonical.encode("utf-8"))


def readSource(path: Path) -> tuple[dict, dict[str, bytes]]:
    """逐层检查普通目录和文件，避免越过符号链接、junction 或其他重解析点。"""
    info = path.lstat()
    reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    if not stat.S_ISDIR(info.st_mode) or reparse:
        raise ValueError("来源必须是普通目录")
    files = {}
    seen = set()
    total = 0
    pending = [path]
    while pending:
        for target in pending.pop().iterdir():
            name = safePath(target.relative_to(path).as_posix())
            if name.casefold() in seen:
                raise ValueError(f"来源大小写重复路径: {name}")
            seen.add(name.casefold())
            if len(seen) > 10000:
                raise ValueError("来源目录条目过多")
            info = target.lstat()
            reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            if reparse or not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
                raise ValueError(f"来源不允许链接或特殊文件: {name}")
            if stat.S_ISDIR(info.st_mode):
                pending.append(target)
                continue
            limit = min(16 * 1024 * 1024, 64 * 1024 * 1024 - total)
            if info.st_size > limit:
                raise ValueError("来源文件大小超限")
            with target.open("rb") as stream:
                data = stream.read(limit + 1)
            if len(data) > limit:
                raise ValueError("来源文件大小超限")
            total += len(data)
            files[name] = data
    try:
        manifest = json.loads(files.pop("source-manifest.json"))
    except (KeyError, json.JSONDecodeError) as error:
        raise ValueError("缺少或无效 source-manifest.json") from error
    verifySource(manifest, files)
    return manifest, files


def render(root: Path, files: dict[str, bytes], version: str) -> dict[Path, bytes]:
    if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version):
        raise ValueError("市场版本无效")
    output = {}
    skillFiles = {path: data for path, data in files.items() if path.startswith("skills/")}
    for host in hosts:
        base = Path("plugins/ava-cr-reports") if host == "openai-workspace" else Path("clients") / host / "plugins/ava-cr-reports"
        prefix = f"templates/{host}/"
        content = {path[len(prefix):]: data for path, data in files.items() if path.startswith(prefix)}
        for path, data in skillFiles.items():
            if path in content and content[path] != data:
                raise ValueError(f"模板与公共 Skill 冲突: {host}/{path}")
            content[path] = data
        for path, data in content.items():
            # 只允许已知 JSON 的明确版本字段替换；文本中的标记不作全局替换。
            if path in versionFields:
                value = json.loads(data)
                for field in versionFields[path]:
                    if value.get(field) != token:
                        raise ValueError(f"模板版本必须为占位符: {host}/{path}/{field}")
                    value[field] = version
                data = encodeJson(value)
            if token.encode() in data:
                raise ValueError(f"未受支持的版本占位符: {host}/{path}")
            output[base / safePath(path)] = data
        mcpFiles = [name for name in (".mcp.json", "mcp.json") if name in content]
        if ".app.json" in content or len(mcpFiles) != 1:
            raise ValueError(f"宿主必须提供一份远程 MCP 配置且不绑定应用 ID: {host}")
        if host == "openai-workspace":
            workspace = json.loads(content.get(".codex-plugin/plugin.json", b"{}"))
            if not isinstance(workspace, dict) or workspace.get("mcpServers") != "./.mcp.json" or "apps" in workspace or mcpFiles != [".mcp.json"]:
                raise ValueError("工作区清单必须通过 mcpServers 引用 ./.mcp.json")

        config = json.loads(content[mcpFiles[0]])
        servers = config.get("mcpServers") if isinstance(config, dict) else None
        if not isinstance(servers, dict) or not servers:
            raise ValueError(f"MCP 配置无服务器: {host}")
        if host == "openai-workspace" and set(servers) != {"crtools"}:
            raise ValueError("工作区模板必须只声明 crtools MCP")
        for server in servers.values():
            url = server.get("url") if isinstance(server, dict) else None
            endpoint = urlsplit(url) if isinstance(url, str) else None
            if endpoint is None or endpoint.scheme != "https" or not endpoint.hostname or endpoint.username is not None or endpoint.password is not None:
                raise ValueError(f"仅允许不含凭据的远程 HTTPS MCP: {host}")
            if any(key in server for key in ("command", "args", "env", "headers")):
                raise ValueError(f"不分发本地进程或静态凭据: {host}")
            if host in ("openai-workspace", "codex-standalone"):
                extensions = server.get("extensions")
                openai = extensions.get("com.openai") if isinstance(extensions, dict) else None
                auth = openai.get("auth") if isinstance(openai, dict) else None
                if server.get("type") != "streamable-http" or not isinstance(auth, dict) or auth.get("type") != "oauth":
                    raise ValueError(f"宿主必须使用 Streamable HTTP 与 OAuth: {host}")
                if host == "codex-standalone" and mcpFiles != ["mcp.json"]:
                    raise ValueError("独立 Codex 必须使用 mcp.json")
                if host == "openai-workspace":
                    scopes = auth.get("baseScopes")
                    if auth.get("client") != {"mode": "dcr"} or not isinstance(scopes, list) or not all(scope in scopes for scope in ("reports", "offline_access", "openid")):
                        raise ValueError("工作区 crtools 必须使用 OAuth 动态注册及所需 scopes")
        if host != "openai-workspace":
            # 每个客户端使用自己的市场根，主工作区索引永远不暴露 standalone。
            market = {"name": f"ava-cr-{host}", "plugins": [{"name": "ava-cr-reports", "source": "./plugins/ava-cr-reports"}]}
            if host == "codex-standalone":
                market["plugins"][0]["source"] = {"source": "local", "path": "./plugins/ava-cr-reports"}
                market["plugins"][0]["policy"] = {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}
                market["plugins"][0]["category"] = "Developer Tools"
                index = ".agents/plugins/marketplace.json"
            elif host == "claude-code":
                market["owner"] = {"name": "AVA"}
                index = ".claude-plugin/marketplace.json"
            elif host == "workbuddy":
                market["owner"] = {"name": "AVA"}
                index = ".codebuddy-plugin/marketplace.json"
            else:
                market["owner"] = {"name": "AVA"}
                index = ".cursor-plugin/marketplace.json"
            output[Path("clients") / host / index] = encodeJson(market)
            if host != "codex-standalone":
                # Git 根发现入口指向宿主专属目录；客户端 ZIP 使用自己的相对根。
                rootMarket = json.loads(json.dumps(market))
                rootMarket["plugins"][0]["source"] = f"./clients/{host}/plugins/ava-cr-reports"
                output[Path(index)] = encodeJson(rootMarket)
    return output


def writeFiles(root: Path, output: dict[Path, bytes], previous: set[str]) -> None:
    """仅删除上次导入登记的旧文件；任何人工修改或符号链接应先由维护者处理。"""
    checkPaths = set(output).union(Path(name) for name in previous)
    for path in checkPaths:
        current = root
        for part in path.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError(f"目标路径包含符号链接: {current}")
    for name in previous.difference(path.as_posix() for path in output):
        target = root / safePath(name)
        if target.is_symlink():
            raise ValueError(f"旧目标路径为符号链接: {name}")
    for path, data in output.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    for name in previous.difference(path.as_posix() for path in output):
        (root / safePath(name)).unlink(missing_ok=True)


def importSource(root: Path, inputDir: Path) -> None:
    manifest, files = readSource(inputDir)
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    output = render(root, files, version)
    output.update({sourceDir / path: data for path, data in files.items()})
    output[sourceDir / "source-manifest.json"] = encodeJson(manifest)
    provenancePath = root / sourceDir / "provenance.json"
    previous = {}
    if provenancePath.exists():
        previous = json.loads(provenancePath.read_text(encoding="utf-8"))["managedFiles"]
        for name, sha in previous.items():
            roots = ("sources/ava-cr-reports/", "plugins/ava-cr-reports/", "clients/")
            indexes = (".claude-plugin/marketplace.json", ".codebuddy-plugin/marketplace.json", ".cursor-plugin/marketplace.json")
            if not name.startswith(roots) and name not in indexes:
                raise ValueError(f"provenance 受管路径越界: {name}")
            target = root / safePath(name)
            if not target.is_file() or digest(target.read_bytes()) != sha:
                raise ValueError(f"受管文件已被人工修改，请先审阅: {name}")
    for path in output:
        target = root / path
        if target.exists() and path.as_posix() not in previous:
            raise ValueError(f"不覆盖未登记文件: {path}")
    provenance = {
        "sourceTreeSha256": sourceTreeDigest(manifest),
        "source": manifest,
        "managedFiles": {path.as_posix(): digest(data) for path, data in sorted(output.items())},
    }
    output[sourceDir / "provenance.json"] = encodeJson(provenance)
    writeFiles(root, output, set(previous))


def validateDistribution(root: Path) -> list[str]:
    provenancePath = root / sourceDir / "provenance.json"
    if not provenancePath.exists():
        return ["缺少 CR 来源 provenance，先导入可信交接目录"]
    try:
        provenance = json.loads(provenancePath.read_text(encoding="utf-8"))
        manifest = provenance["source"]
        if json.loads((root / sourceDir / "source-manifest.json").read_bytes()) != manifest:
            raise ValueError("来源清单与 provenance 不一致")
        files = {row["path"]: (root / sourceDir / safePath(row["path"])).read_bytes() for row in manifest["files"]}
        verifySource(manifest, files)
        if provenance.get("sourceTreeSha256") != sourceTreeDigest(manifest):
            raise ValueError("来源目录摘要不一致，请从可信来源目录重新导入")
        version = (root / "VERSION").read_text(encoding="utf-8").strip()
        expected = render(root, files, version)
        errors = []
        for folder in (root / sourceDir, root / "plugins/ava-cr-reports", root / "clients"):
            if folder.is_symlink() or any(path.is_symlink() for path in folder.rglob("*")):
                errors.append(f"分发目录不允许符号链接: {folder}")
        for path, data in expected.items():
            target = root / path
            if not target.is_file() or target.read_bytes() != data:
                errors.append(f"CR 产物与来源/市场版本不一致: {path}")
        for name, sha in provenance["managedFiles"].items():
            target = root / safePath(name)
            if not target.is_file() or digest(target.read_bytes()) != sha:
                errors.append(f"CR provenance 内容漂移: {name}")
        # 同步可清理旧格式文件。校验同时覆盖来源目录、插件和客户端索引。
        expected.update({sourceDir / path: data for path, data in files.items()})
        expected[sourceDir / "source-manifest.json"] = encodeJson(manifest)
        if provenance["managedFiles"] != {path.as_posix(): digest(data) for path, data in expected.items()}:
            errors.append("CR provenance 受管文件清单与渲染结果不一致")
        expected[sourceDir / "provenance.json"] = b""
        for base in (Path("plugins/ava-cr-reports"), Path("clients"), sourceDir):
            actual = {path.relative_to(root) for path in (root / base).rglob("*") if path.is_file()}
            if actual != {path for path in expected if path.is_relative_to(base)}:
                errors.append(f"CR 目录存在未登记文件: {base}")
        return errors
    except (ValueError, KeyError, TypeError, OSError) as error:
        return [f"CR 分发校验失败: {error}"]


def versionOutputs(root: Path, version: str) -> dict[Path, bytes]:
    """供统一版本脚本在写前生成新宿主产物及更新后的摘要，不改变源模板。"""
    provenancePath = sourceDir / "provenance.json"
    provenance = json.loads((root / provenancePath).read_text(encoding="utf-8"))
    files = {row["path"]: (root / sourceDir / row["path"]).read_bytes() for row in provenance["source"]["files"]}
    output = render(root, files, version)
    for path, data in output.items():
        provenance["managedFiles"][path.as_posix()] = digest(data)
    output[provenancePath] = encodeJson(provenance)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sourceDirectory", type=Path)
    args = parser.parse_args()
    try:
        importSource(repoDir, args.sourceDirectory)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print("Imported verified ava-cr-reports source; review git diff before committing.")


if __name__ == "__main__":
    main()
