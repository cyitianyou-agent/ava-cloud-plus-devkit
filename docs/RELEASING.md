# 发布指南

本市场采用统一版本发布：根 `VERSION` 与 `plugins/*/.codex-plugin/plugin.json` 的 `version` 必须一致。两个插件可独立安装，但当前不采用独立版本号，以便一个 Git 标签完整还原市场快照。

## 版本选择

- `PATCH`：兼容的文档、规则或模板修正。
- `MINOR`：兼容地新增 Skill、模板或能力。
- 不兼容的插件/Skill 移出、命名空间变化需明确迁移说明，并按语义化版本及 0.x 阶段约定选择版本，不作为无提示补丁发布。

`0.3.0` 完成首次多插件拆分：Cloud+ 保留原插件标识，报表能力移入独立插件。后续普通维护不擅自执行版本升级。

## 发布步骤

1. 在准备发布的分支运行 `python scripts/bump_version.py X.Y.Z`，同步全部插件 manifest 与 `VERSION`。
2. 把 `CHANGELOG.md` 的 `[Unreleased]` 内容移入 `[X.Y.Z] - YYYY-MM-DD`，更新比较链接和安装说明中的未发布提示。
3. 运行 `python scripts/validate.py`、`python -m unittest discover -s scripts/tests` 和 `git diff --check`。
4. 核对两个插件能各自分发，技能与资源无跨插件文件依赖，安装迁移说明准确。
5. 提交并合并到 `main`。
6. 经明确发布授权后创建并推送带注释标签，例如 `git tag -a vX.Y.Z -m "Release vX.Y.Z"`，再执行约定的推送。

`release.yml` 验证整个市场、测试以及标签与 `VERSION` 的一致性，再创建 GitHub Release；当前 Release 说明取自带注释标签。普通用户可以跟随 `main`，要求可复现的用户可以固定市场标签。

## 发布前检查

- 市场恰有两个已登记插件；目录、manifest 名称与 source 路径一致。
- Cloud+ 的 8 个 Skill 和报表的 1 个 Skill 归属正确，名称唯一、frontmatter 合法。
- 插件仅引用自己分发的资源，可选跨插件协作没有磁盘路径依赖。
- 插件内携带许可证；没有本机路径、凭据、连接串或临时产物。
- `VERSION`、全部 manifest 和 Git 标签一致。
- README、安装与迁移说明反映本次实际发布内容。
