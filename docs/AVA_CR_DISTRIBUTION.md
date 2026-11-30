# AVA CR 报表助手分发

本仓负责客户端分发。crtools 主仓维护服务、Skill 与各宿主配置模板，并调用本仓脚本从本地交接目录同步受管产物。

## 选择宿主入口

| 宿主 | 本仓入口 | 连接方式与边界 |
| --- | --- | --- |
| ChatGPT 网页 | OpenAI 插件目录，待公开审核通过后安装 | With MCP 的送审包与说明由 crtools 维护 |
| Codex 市场 | 根 `.agents/plugins/marketplace.json` 第三项 `ava-cr-reports` | 标准 Agent Plugins 1.0 根清单、HTTPS MCP 与 OAuth |
| Claude Code | `clients/claude-code/.claude-plugin/marketplace.json` | 原生插件与 HTTP MCP；由客户端进行 OAuth 登录 |
| WorkBuddy / CodeBuddy | `clients/workbuddy/.codebuddy-plugin/marketplace.json` | CodeBuddy 原生市场目录与远程 MCP 配置；WorkBuddy UI 接受格式仍待实机验证 |
| Cursor | `clients/cursor/.cursor-plugin/marketplace.json` | 原生市场索引指向 Agent Plugins 1.0 插件目录；按团队/私有插件导入流程使用 |

这里的目录是分发端产物，不等于已完成各客户端在线安装验收。WorkBuddy/Cursor 团队市场的可见性、审批与账户权限由实际宿主决定；不宣称把 Git URL 填入任意客户端就能安装。私有仓用户必须先有仓库读取权限，或由管理员获取 Release 附件并通过获准的团队分发渠道导入，不能在 URL 中嵌入访问令牌。

Codex 使用根市场中的 `ava-cr-reports@ava-cloud-plus-devkit`。原先使用 `ava-cr-codex-standalone` 或手工配置 `crtools` MCP 的用户，可先停用旧入口再启用根市场插件，避免重复连接。各客户端的安装与 OAuth 仍需实测。GitHub 市场入口适用于支持该清单的 Codex 客户端，ChatGPT 网页走 OpenAI 插件目录。

Claude Code、Cursor 与 CodeBuddy 的 Git 根发现入口分别为根 `.claude-plugin/marketplace.json`、`.cursor-plugin/marketplace.json` 和 `.codebuddy-plugin/marketplace.json`，只指向自己的客户端插件目录。各客户端 ZIP 同时包含相应原生索引，路径相对 ZIP 解压后的根。WorkBuddy UI 与 CodeBuddy 的兼容性尚待实机验证，不宣称二者完全等价。

## 来源与导入

主仓交接格式为 `formatVersion=1`。`source-manifest.json` 记录完整 `sourceCommit`、`platformVersion`、`skillVersion`、`catalogRevision`、`toolInputsSha256`，以及除清单自身外全部文件的路径、大小和 SHA-256。接收 `skills/ava-cr-reports/` 与四份模板。`templates/codex-standalone/` 生成根市场主包，其余三份生成各自的客户端目录。

在本仓根运行：

```powershell
python scripts/cr_distribution.py <crtools生成的本地来源目录>
```

来源目录包含根 `source-manifest.json`、`skills/` 和 `templates/`。同步脚本先核验清单和全部文件，再写入来源记录与宿主产物。`provenance.json` 的 `sourceTreeSha256` 取逐文件清单中 `path`、`size` 和 `sha256` 三字段，按路径排序，以 UTF-8 紧凑 JSON 序列化（对象键排序），再计算 SHA-256。CI 独立复算该摘要。首次从旧格式迁移时，脚本先按原 `managedFiles` 检查已登记文件，再写入新记录。

重新导入前会检查受管文件是否被人工改动，不覆盖未登记文件。来源减少文件时，仅清理由前次导入登记的旧文件；不清理用户目录。受管来源、生成目录和根宿主索引使用 Git `-text` 保留上游原始字节，避免 Windows 与 Linux checkout 改变摘要。导入失败需检查原因，不能跳过摘要校验或手改 provenance。

来源中合法 CRLF 文档使用 `cr-at-eol` 做空白检查，仍检查行尾空格、空白尾行和缩进错误；Shell `.sh` 文件则明确拒绝 CR，确保保留 LF。

## 版本与打包

根 `VERSION` 是插件和宿主清单版本的唯一权威。导入时只在已知 JSON 清单的顶层 `version` 字段替换 `__MARKETPLACE_VERSION__`；其他位置出现占位符会报错。主仓平台版、Skill 版和工具目录摘要保留为来源信息，不用平台构建号给市场升版。

准备发布时使用 `bump_version.py` 同步三个插件、三个独立客户端目录及其 provenance。Skill 内的版本用于追溯来源。然后运行：

```powershell
python scripts/validate.py
python -m unittest discover -s scripts/tests
python scripts/package_release.py --output dist/release
```

输出目录必须不存在或为空，避免旧包混入新 Release。产物包括三个主插件 ZIP、三个独立客户端 ZIP、独立 `ava-cr-reports-skill-<版本>.zip`、来源 provenance JSON 与 `SHA256SUMS`。ZIP 保留隐藏清单，固定顺序和时间戳。Shell 脚本保留可执行权限。独立 Skill ZIP 根包含 `ava-cr-reports/`，适合只导入技能的宿主，其服务连接需独立配置。

AVA CR 报表助手首次纳入市场的版本为 `0.4.0`。Release 工作流在版本标签推送时校验、测试、打包并上传附件。本地包可用于发布前验收。

## 验证的边界

静态校验覆盖来源摘要、版本、模板与远程 MCP 配置。客户端安装、OAuth 登录、真实 RPT 编辑及数据库查询需要在线验收。主仓随 Skill 分发的验收说明与 `skill-version.json` 记录已有验证范围。
