# 发布指南

本市场采用统一版本发布：根 `VERSION` 与三个主插件 manifest、AVA CR 各宿主插件清单的版本必须一致。各插件可独立安装；平台版与 Skill 来源版仅记录在 provenance，不作为市场版本。

## 版本选择

- `PATCH`：兼容的文档、规则或模板修正。
- `MINOR`：兼容地新增 Skill、模板或能力。
- 不兼容的插件/Skill 移出、命名空间变化需明确迁移说明，并按语义化版本及 0.x 阶段约定选择版本，不作为无提示补丁发布。

`0.3.0` 完成首次多插件拆分：Cloud+ 保留原插件标识，报表能力移入独立插件。后续普通维护不擅自执行版本升级。

## 发布步骤

1. 在准备发布的分支运行 `python scripts/bump_version.py X.Y.Z`，同步全部插件 manifest 与 `VERSION`。
2. 把 `CHANGELOG.md` 的 `[Unreleased]` 内容移入 `[X.Y.Z] - YYYY-MM-DD`，更新比较链接和安装说明中的未发布提示。
3. 运行 `python scripts/validate.py`、`python -m unittest discover -s scripts/tests` 和 `git diff --check`。
4. 核对三个插件能各自分发，技能与资源无跨插件文件依赖；运行 `python scripts/package_release.py --output dist/release`，审阅来源、附件及 SHA256SUMS，输出目录应为空。
5. 提交并合并到 `main`。
6. 经明确发布授权后创建并推送带注释标签，例如 `git tag -a vX.Y.Z -m "Release vX.Y.Z"`，再执行约定的推送。

`release.yml` 验证整个市场、测试以及标签与 `VERSION` 的一致性，再打包并创建带附件的 GitHub Release；说明取自带注释标签。附件含三个主插件、各 CR 独立客户端、独立 Skill、provenance 与 SHA256SUMS。普通用户可跟随 `main`，可复现安装使用已实际发布的标签。

## 发布前检查

- 市场包含 Cloud+、Crystal/Jasper 迁移及 AVA CR。AVA CR 主包使用标准根清单、远程 OAuth MCP 和 Skill。
- Cloud+ 的 8 个 Skill、Jasper 迁移和 AVA CR 各 1 个 Skill 归属正确、frontmatter 合法。
- 插件仅引用自己分发的资源，可选跨插件协作没有磁盘路径依赖。
- 插件内携带许可证；没有本机路径、凭据、连接串或临时产物。
- `VERSION`、全部 manifest 和 Git 标签一致。
- README、安装与迁移说明反映本次实际发布内容。
