"""测试专用的虚构来源；只写测试临时目录，不代表实际已注册应用。"""

from pathlib import Path

import cr_distribution as distribution


def createSource(root: Path) -> Path:
    files = {"skills/ava-cr-reports/SKILL.md": b"---\nname: ava-cr-reports\ndescription: Test only\n---\n"}
    for host in distribution.hosts:
        manifestPath = {
            "openai-workspace": ".codex-plugin/plugin.json",
            "codex-standalone": "plugin.json",
            "claude-code": ".claude-plugin/plugin.json",
            "workbuddy": ".workbuddy-plugin/plugin.json",
            "cursor": "plugin.json",
        }[host]
        manifest = {"name": "ava-cr-reports", "version": distribution.token,
                    "description": "Test only", "author": {"name": "test"},
                    "skills": "./skills/", "interface": {"defaultPrompt": ["Test"]}}
        if host == "openai-workspace":
            manifest["apps"] = "./.app.json"
            config = {"apps": {"crtools": {"id": "asdk_app_TestOnly"}}}
            configPath = ".app.json"
        else:
            server = {"type": "http", "url": "https://example.test/mcp"}
            if host == "codex-standalone":
                server["type"] = "streamable-http"
                server["extensions"] = {"com.openai": {"auth": {"type": "oauth", "client": {"mode": "dcr"}}}}
            config = {"mcpServers": {"crtools": server}}
            configPath = ".mcp.json" if host == "claude-code" else "mcp.json"
        files[f"templates/{host}/{manifestPath}"] = distribution.encodeJson(manifest)
        files[f"templates/{host}/{configPath}"] = distribution.encodeJson(config)
    manifest = {"formatVersion": 1, "name": "ava-cr-reports", "sourceCommit": "a" * 40,
                "platformVersion": "1.0.0", "skillVersion": "2.0.0", "catalogRevision": "c" * 64,
                "toolInputsSha256": "b" * 64,
                "files": [{"path": path, "size": len(data), "sha256": distribution.digest(data)} for path, data in files.items()]}
    path = root / "input"
    for name, data in files.items():
        target = path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (path / "source-manifest.json").write_bytes(distribution.encodeJson(manifest))
    return path
