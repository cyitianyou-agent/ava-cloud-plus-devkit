# Changelog

本项目的显著变更记录在此文件中，格式参考 Keep a Changelog，版本号遵循语义化版本。

## [Unreleased]

### Changed

- AVA CR 工作区包改为通过 `.mcp.json` 声明远程 OAuth MCP，移除旧应用 ID 绑定。网页端识别及使用待实测。

### Fixed

- 移除 AVA CR 工作区 `.mcp.json` 中被 GitHub 市场导入器拒绝的顶层 `$schema` 字段。

## [0.4.1] - 2026-11-30

### Added

- 新增 `marketplaces/ava-cr-workspace` 子市场，仅导入沿用既有应用引用的 AVA CR 工作区插件。

## [0.4.0] - 2026-11-30

### Added

- 独立 `ava-cr-reports` 插件，工作区引用已注册 AVA CR 应用，配套独立 Codex、Claude Code、WorkBuddy、Cursor 客户端目录与 Skill 分发。
- 主仓本地目录同步、逐文件摘要校验、来源 provenance、受管内容漂移检查及统一市场版本渲染。
- Release 附件打包：插件 ZIP、客户端 ZIP、独立 Skill ZIP、来源记录与 SHA256SUMS。

### Changed

- 市场保留原有身份并增加第三项。版本、校验、测试和发布工作流覆盖新增分发。

## [0.3.0] - 2026-09-11

### Added

- `implementing-ava-cloud-business-object` Skill，以单个业务对象为单位贯通 XML、Java BO/REST、TypeScript 枚举收发、Application/View、注册和保存重载验证。
- 独立 `crystal-reports-to-jasper` 插件，分发原报表迁移 Skill 及其全部参考资料与模板。

### Changed

- 仓库改为两个插件的 marketplace：Cloud+ 插件保留 `ava-cloud-plus-devkit` 标识，所有插件移入 `plugins/<plugin-name>/`，根目录不再是插件。
- 报表迁移从 Cloud+ 插件移出；需要报表的原用户应另装 `crystal-reports-to-jasper`，原 Skill 名称保持不变，插件命名空间改变。
- 多对象交付、单对象贯通和单层实现分别提供入口；报表与 Cloud+ 仅通过可选产物交接，不跨插件引用文件。
- 校验、版本脚本、CI 和安装发布说明适配多插件归属、独立打包边界与统一版本发布。

- 收紧完整交付 Skill 的触发范围；单层修复直接使用对应开发 Skill，前后端入口按改动范围读取源码与参考小节。
- 连续交付复用已确认事实和未失效的验证证据，集中报告阶段结果；生成后仍需业务实现时合并构建，最终验收仅补缺失或失效的证据。
- 已有对象的少量字段变化可按确认模型最小同步，避免强制生成整个模块；保留显式生成要求、候选隔离和增量合并保护。
- 加强生成合并前的成员范围与删除差异审阅，保留既有页面结构及行为；批量迁移先核对页面映射，已授权并行工作时集中处理共享文件与构建。

## [0.2.0] - 2026-09-03

### Added

- `delivering-ava-cloud-plus-feature` Skill，建立交付契约并按业务建模、代码生成、后端、前端、数据库和验收阶段编排完整功能。
- `evolving-ava-cloud-plus-database` Skill，基于 `btulz.transforms` 的 core `ds`、`dsJar`、`sql` 与 bobas `ds/init` 命令落地数据结构、初始化 SQL 和初始业务数据，并执行后置核验。
- `verifying-ava-cloud-plus-feature` Skill，按验收条件检查 datastructures、Java、REST、TypeScript、数据库和实际业务行为的一致性。
- 完整功能开发流程文档，明确 Skill 顺序、阶段交接、构建与数据库门禁及失败返回规则。
- `ava-cloud-plus-backend-development` Skill，覆盖 AVA Cloud+ Java 后端业务对象、规则、跨对象逻辑、仓储、REST、初始化资源和测试。
- `generating-ava-cloud-code` Skill，使用 `btulz.transforms` 从业务对象 Excel 或 XML 隔离生成前后端代码；Excel 会先转换、校验并去重汇总为 XML，再按空模块、新增对象、新增模型或新增字段执行安全复制与增量合并。

### Changed

- 现有建模、代码生成、后端、前端和报表 Skill 增加其在完整开发流程中的位置与交接边界。
- 将完整功能流程重编排为条件分支：后端、TypeScript PC 前端和可选报表共享已确认模型，并在构建门禁后按需进入数据库和最终验收。
- 统一阶段所有权和交接结果；业务对象 Skill 现在同时负责创建、更新和校验 Excel 转换模型，代码生成不再自行定义模型语义。
- 当前前端生成、实现和验收范围统一为 `bsui/c` PC 端；模板产生的 `bsui/m` 候选明确跳过。
- 最终验收与数据库前构建门禁分离，并补充 JasperReports 静态、编译、数据和版式验收边界。
- 统一主数据键规则：主表以 `DocEntry` 为主键、`Code` 为唯一键，行表以 `Code + LineId` 为联合主键。
- 按 Application 类型、JSONModel 使用场景和控件类别拆分前端参考资料，减少局部任务加载无关规范和示例。

## [0.1.0] - 2026-09-02

### Added

- 初始 Codex 插件与 Git marketplace manifest。
- `ava-cloud-plus-frontend-development` Skill。
- `generating-ava-cloud-business-objects` Skill。
- `converting-crystal-reports-to-jasper` Skill。
- 安装、更新、贡献、安全与发布文档。
- 本地校验、语义化版本更新和 GitHub Actions 工作流。

[Unreleased]: https://github.com/cyitianyou-agent/ava-cloud-plus-devkit/compare/v0.4.1...HEAD
[0.4.1]: https://github.com/cyitianyou-agent/ava-cloud-plus-devkit/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/cyitianyou-agent/ava-cloud-plus-devkit/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/cyitianyou-agent/ava-cloud-plus-devkit/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/cyitianyou-agent/ava-cloud-plus-devkit/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/cyitianyou-agent/ava-cloud-plus-devkit/releases/tag/v0.1.0
