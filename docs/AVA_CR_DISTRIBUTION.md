# AVA CR 报表助手分发

本仓负责私有工作区及客户端分发。crtools 主仓维护服务、Skill 与各宿主模板，并调用本仓脚本从本地目录同步受管产物。

## 选择宿主入口

| 宿主 | 本仓入口 | 连接方式与边界 |
| --- | --- | --- |
| ChatGPT / OpenAI 工作区 | 根市场第三项 `ava-cr-reports` | 清单通过 `mcpServers` 引用 `./.mcp.json`，声明远程 HTTPS 与 OAuth DCR |
| 仅导入 AVA CR 的工作区 | `marketplaces/ava-cr-workspace` | 只登记 AVA CR，引用同一个工作区插件目录 |
| 独立 Codex | `clients/codex-standalone/` 的独立 `.agents/plugins/marketplace.json` | Agent Plugins 1.0 清单与 HTTPS MCP，OAuth DCR；市场名 `ava-cr-codex-standalone` |
| Claude Code | `clients/claude-code/.claude-plugin/marketplace.json` | 原生插件与 HTTP MCP；由客户端进行 OAuth 登录 |
| WorkBuddy / CodeBuddy | `clients/workbuddy/.codebuddy-plugin/marketplace.json` | CodeBuddy 原生市场目录与远程 MCP 配置；WorkBuddy UI 接受格式仍待实机验证 |
| Cursor | `clients/cursor/.cursor-plugin/marketplace.json` | 原生市场索引指向 Agent Plugins 1.0 插件目录；按团队/私有插件导入流程使用 |

这里的目录是分发端产物，不等于已完成各客户端在线安装验收。WorkBuddy/Cursor 团队市场的可见性、审批与账户权限由实际宿主决定；不宣称把 Git URL 填入任意客户端就能安装。私有仓用户必须先有仓库读取权限，或由管理员获取 Release 附件并通过获准的团队分发渠道导入，不能在 URL 中嵌入访问令牌。

工作区包使用 `.mcp.json` 提供连接配置。管理员在实际导入后，应检查同步报告、工具发现和成员 OAuth。GitHub 导入的 MCP 插件可能被标为仅桌面端，网页端是否识别连接并可用须实测。独立 Skill ZIP 只提供技能，服务连接由宿主配置。见 [OpenAI 导入说明](https://learn.chatgpt.com/docs/enterprise/plugin-management#desktop-only-plugins)。

只需要 AVA CR 时，从工作区管理后台选择「从 GitHub 导入插件市场」。来源填写 `https://github.com/cyitianyou-agent/ava-cloud-plus-devkit`，路径填写 `marketplaces/ava-cr-workspace`，分支填写 `main`。子市场通过 `git-subdir` 跟随 `main` 上现有的工作区插件，授权导入的 GitHub 账户需要仓库读取权限。工作区之前导入的插件仍由管理员在工作区设置中管理可用范围。见 [OpenAI 导入说明](https://learn.chatgpt.com/docs/enterprise/plugin-management#configure-a-marketplace-sync)。

独立 Codex 在已取得仓库副本后，可以将 `clients/codex-standalone` 作为独立市场根注册，再安装 `ava-cr-reports@ava-cr-codex-standalone`。不要以根仓库再次注册相同市场来切换连接方式。主工作区插件和独立直连版本不应在同一个宿主同时启用；已有手工 `crtools` MCP 配置时先在客户端确认并选择保留哪一项，不自动改个人配置。

Claude Code、Cursor 与 CodeBuddy 的 Git 根发现入口分别为根 `.claude-plugin/marketplace.json`、`.cursor-plugin/marketplace.json` 和 `.codebuddy-plugin/marketplace.json`，只指向自己的客户端插件目录。各客户端 ZIP 同时包含相应原生索引，路径相对 ZIP 解压后的根。WorkBuddy UI 与 CodeBuddy 的兼容性尚待实机验证，不宣称二者完全等价。

独立 Codex 没有依赖 Git URL 子目录发现：先下载对应 Release ZIP 解压，或 clone 本仓，再注册本地 `clients/codex-standalone`。更新该入口需更新克隆或替换本地 ZIP 后重装；不能用 `marketplace upgrade` 宣称自动刷新本地来源。具体 UI 与 OAuth 能力仍需在所用客户端版本验证。

## 来源与导入

主仓交接格式为 `formatVersion=1`。`source-manifest.json` 记录完整 `sourceCommit`、`platformVersion`、`skillVersion`、`catalogRevision`、`toolInputsSha256`，以及除清单自身外全部文件的路径、大小和 SHA-256。只接收 `skills/ava-cr-reports/` 与约定的五个 `templates/<host>/` 内容。

在本仓根运行：

```powershell
python scripts/cr_distribution.py <crtools生成的本地来源目录>
```

来源目录包含根 `source-manifest.json`、`skills/` 和 `templates/`。同步脚本先核验清单和全部文件，再写入来源记录与宿主产物。`provenance.json` 的 `sourceTreeSha256` 取逐文件清单中 `path`、`size` 和 `sha256` 三字段，按路径排序，以 UTF-8 紧凑 JSON 序列化（对象键排序），再计算 SHA-256。CI 独立复算该摘要。首次从旧格式迁移时，脚本先按原 `managedFiles` 检查已登记文件，再写入新记录。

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

AVA CR 报表助手首次纳入市场的版本为 `0.4.0`。Release 工作流在版本标签推送时校验、测试、打包并上传附件。本地包可用于发布前验收。

## 验证的边界

静态校验覆盖来源、版本、模板及远程连接配置。工作区网页识别、OAuth 登录、真实 RPT 编辑与各宿主安装都需在对应环境验证。主仓随 Skill 分发的验收说明与 `skill-version.json` 记录已有验证范围。
