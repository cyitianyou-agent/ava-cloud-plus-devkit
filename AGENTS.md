# Repository Guidelines

## 项目定位

本仓库是可被 Codex 注册的 `ava-cloud-plus-devkit` Git marketplace。根目录只负责市场、维护与发布；`plugins/` 下分别发布 Cloud+、Crystal/Jasper 迁移及 AVA CR 报表助手三个独立插件。

## 目录与权威来源

- Cloud+ 和 Crystal/Jasper 使用 `plugins/<plugin-name>/.codex-plugin/plugin.json`。AVA CR 使用由来源同步生成的标准 `plugins/ava-cr-reports/plugin.json`。
- `.agents/plugins/marketplace.json`：Git marketplace 清单；每个条目使用仓库内的 `./plugins/<plugin-name>` 本地相对源，不指向根目录。
- `plugins/<plugin-name>/skills/<skill-name>/SKILL.md`：每个 Skill 的入口；目录名必须与 frontmatter 的 `name` 完全一致。
- 各 Skill 的 `references/`：较长的规则和参考资料，仅按需读取。
- 各 Skill 的 `assets/`：模板和其他必须随所属插件分发的资源。
- `VERSION`：市场统一发布版本；必须与所有插件 manifest 中的 `version` 一致。
- `CHANGELOG.md`：所有用户可见变更的版本记录。
- `docs/`：安装、更新、维护和发布说明。
- `sources/ava-cr-reports/`：可信 crtools 交接目录的内容与 provenance；禁止手改受管源文件及渲染结果，使用目录同步脚本更新。
- `clients/<host>/`：Claude Code、WorkBuddy 和 Cursor 的 AVA CR 产物与各自索引。Codex 使用根市场第三项。

## 修改约束

- 插件必须可独立分发。Skill 只引用所属插件内的相对路径；同插件的纵向路由可引用横向 Skill，不跨插件读取文件或依赖仓库根资料。外部插件协作必须是可选能力，并说明缺失时如何继续。
- 不要把凭据、数据库连接串、服务器信息、客户数据、未脱敏报表或其他敏感内容提交到仓库。
- 修改模板或参考资料时保持原有格式、编码和领域约束；不要顺便重排或批量格式化无关内容。
- 新增、删除、迁移或重命名插件/Skill 时，同步检查 marketplace、各 manifest、README、CHANGELOG 和 `scripts/validate.py` 中的归属与名称约束。
- 不添加 `.mcp.json`、`.app.json` 或相应 manifest 字段，除非该集成已经真实实现并经过验证。
- 不手工修改 Codex 的个人 marketplace、全局配置或插件缓存来替代仓库内的正确实现。

## 写作与代码风格

- 面向维护者的说明优先使用中文；代码、命令、标识符和官方字段名保留英文。
- 新增变量优先使用简洁的 camelCase 名称，通常控制为一到两个英文单词。
- 每行只写一条语句，避免把多条操作堆叠在同一行。
- 新增代码注释应说明意图、约束、边界条件和关键步骤，不重复代码字面行为。
- Markdown 链接优先使用相对路径，确保 GitHub 与本地克隆都能正确访问。

## 验证要求

修改后至少在仓库根目录运行：

```powershell
python scripts/validate.py
```

提交前还应检查：

```powershell
git diff --check
git status --short
```

校验失败时应先修复根因，不得通过删除必要规则、跳过文件或放宽约束来掩盖问题。

## 版本与发布

- 遵循语义化版本 `MAJOR.MINOR.PATCH`。
- 只有明确准备发布时才运行 `python scripts/bump_version.py X.Y.Z`；普通文档或维护提交不要擅自升级版本。
- 用户可见行为、Skill、模板或安装方式发生变化时，更新 `CHANGELOG.md` 的 `[Unreleased]`。
- 标签、Release 和完整发布步骤遵循 `docs/RELEASING.md`。

## Git 工作流

- 默认分支为 `main`，远程仓库使用 SSH：`git@github.com:cyitianyou-agent/ava-cloud-plus-devkit.git`。
- 提交信息采用 Conventional Commits，例如 `feat:`、`fix:`、`docs:` 或 `chore:`。
- 保留用户已有改动，不重置、不覆盖、不删除与当前任务无关的文件。
- 未经明确要求，不创建标签、不发布 Release、不推送远程，也不使用强制推送。
