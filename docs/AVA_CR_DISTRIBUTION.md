# AVA CR 报表助手分发

本仓负责客户端分发；crtools 主仓维护服务、Skill 与各宿主配置模板。只从可信主仓交接包导入，不手工修改 `sources/ava-cr-reports/`、`plugins/ava-cr-reports/` 和对应 `clients/` 下的受管产物。

## 选择宿主入口

| 宿主 | 本仓入口 | 连接方式与边界 |
| --- | --- | --- |
| ChatGPT / OpenAI 工作区 | 根市场第三项 `ava-cr-reports` | `.app.json` 引用已有已注册应用；不附带直连 MCP，不重新注册同名应用 |
| 独立 Codex | `clients/codex-standalone/` 的独立 `.agents/plugins/marketplace.json` | Agent Plugins 1.0 清单与 HTTPS MCP，OAuth DCR；市场名 `ava-cr-codex-standalone` |
| Claude Code | `clients/claude-code/.claude-plugin/marketplace.json` | 原生插件与 HTTP MCP；由客户端进行 OAuth 登录 |
| WorkBuddy / CodeBuddy | `clients/workbuddy/.codebuddy-plugin/marketplace.json` | CodeBuddy 原生市场目录与远程 MCP 配置；WorkBuddy UI 接受格式仍待实机验证 |
| Cursor | `clients/cursor/.cursor-plugin/marketplace.json` | 原生市场索引指向 Agent Plugins 1.0 插件目录；按团队/私有插件导入流程使用 |

这里的目录是分发端产物，不等于已完成各客户端在线安装验收。WorkBuddy/Cursor 团队市场的可见性、审批与账户权限由实际宿主决定；不宣称把 Git URL 填入任意客户端就能安装。私有仓用户必须先有仓库读取权限，或由管理员获取 Release 附件并通过获准的团队分发渠道导入，不能在 URL 中嵌入访问令牌。

工作区用户在允许的应用管理入口中使用现有 AVA CR 应用，再启用本 Skill；管理员的应用授权及项目权限仍然生效。Skill ZIP 本身不创建应用、不处理 OAuth 登录，也不赋予平台权限。

独立 Codex 在已取得仓库副本后，可以将 `clients/codex-standalone` 作为独立市场根注册，再安装 `ava-cr-reports@ava-cr-codex-standalone`。不要以根仓库再次注册相同市场来切换连接方式。主工作区插件和独立直连版本不应在同一个宿主同时启用；已有手工 `crtools` MCP 配置时先在客户端确认并选择保留哪一项，不自动改个人配置。

Claude Code、Cursor 与 CodeBuddy 的 Git 根发现入口分别为根 `.claude-plugin/marketplace.json`、`.cursor-plugin/marketplace.json` 和 `.codebuddy-plugin/marketplace.json`，只指向自己的客户端插件目录。各客户端 ZIP 同时包含相应原生索引，路径相对 ZIP 解压后的根。WorkBuddy UI 与 CodeBuddy 的兼容性尚待实机验证，不宣称二者完全等价。

独立 Codex 没有依赖 Git URL 子目录发现：先下载对应 Release ZIP 解压，或 clone 本仓，再注册本地 `clients/codex-standalone`。更新该入口需更新克隆或替换本地 ZIP 后重装；不能用 `marketplace upgrade` 宣称自动刷新本地来源。具体 UI 与 OAuth 能力仍需在所用客户端版本验证。

## 来源与导入

主仓交接格式为 `formatVersion=1`。`source-manifest.json` 记录完整 `sourceCommit`、`platformVersion`、`skillVersion`、`catalogRevision`、`toolInputsSha256`，以及除清单自身外全部文件的路径、大小和 SHA-256。只接收 `skills/ava-cr-reports/` 与约定的五个 `templates/<host>/` 内容。

在本仓根运行：

```powershell
python scripts/cr_distribution.py <可信主仓导出的ava-cr-marketplace-source.zip> --sha256 <可信渠道提供的SHA256>
```

导入器先完整核验 ZIP，拒绝路径穿越、Windows 特殊路径、大小写重复、链接、超限内容及清单差异。核验后保存原始来源文件，生成宿主产物，并在 `sources/ava-cr-reports/provenance.json` 记录 ZIP 摘要、来源清单和受管输出摘要。SHA-256 用于检测内容变化，不代替来源身份认证；预期 ZIP 摘要应从可信交接渠道核对。

重新导入前会检查受管文件是否被人工改动，不覆盖未登记文件。来源减少文件时，仅清理由前次导入登记的旧文件；不清理用户目录。受管来源、生成目录和根宿主索引使用 Git `-text` 保留上游原始字节，避免 Windows 与 Linux checkout 改变摘要。导入失败需检查原因，不能跳过摘要校验或手改 provenance。

来源中合法 CRLF 文档使用 `cr-at-eol` 做空白检查，仍检查行尾空格、空白尾行和缩进错误；Shell `.sh` 文件则明确拒绝 CR，确保保留 LF。

## 版本与打包

根 `VERSION` 是插件和宿主清单版本的唯一权威。导入时只在已知 JSON 清单的顶层 `version` 字段替换 `__MARKETPLACE_VERSION__`；其他位置出现占位符会报错。主仓平台版、Skill 版和工具目录摘要保留为来源信息，不用平台构建号给市场升版。

准备发布时使用现有 `bump_version.py` 同步三个插件、四个独立客户端目录及其 provenance；不直接替换 Skill 内来源版本信息。然后运行：

```powershell
python scripts/validate.py
python -m unittest discover -s scripts/tests
python scripts/package_release.py --output dist/release
```

输出目录必须不存在或为空，避免旧包混入新 Release。产物包括三个主插件 ZIP、四个独立客户端 ZIP、独立 `ava-cr-reports-skill-<版本>.zip`、来源 provenance JSON 与 `SHA256SUMS`。ZIP 保留隐藏清单，固定顺序和时间戳；Shell 脚本保留可执行权限。独立 Skill ZIP 根包含 `ava-cr-reports/`，适合只导入技能的宿主，其服务连接需独立配置。

Release 工作流只在已授权推送版本标签时运行，先校验和测试，再上传这些附件；修改工作流或本地打包不会自动发布。本轮保留 `0.3.0`，新增内容留在 `[Unreleased]`，不要把现有远程 `v0.3.0` 当成已包含 CR 助手。

## 验证的边界

静态校验确认来源、版本、模板、应用引用和直连配置一致；它不能证明 OAuth 登录、真实 RPT 编辑、数据库查询或每个客户端的安装成功。主仓随 Skill 分发的验收说明与 `skill-version.json` 保留其原有范围，客户端验收应逐项记录真实结果，不以 ZIP 构建成功代替在线验证。
