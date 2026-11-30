# AVA Cloud+ Devkit Marketplace

本仓库是一个 Codex Git marketplace，提供三个可分别安装的插件。根目录负责市场清单、校验和统一发布，实际插件位于 `plugins/`。

## 选择插件

| 插件 | 内容 | 适用范围 |
| --- | --- | --- |
| [ava-cloud-plus-devkit](plugins/ava-cloud-plus-devkit/.codex-plugin/plugin.json) | 8 个 Skill：单对象贯通、建模、生成、Java、TypeScript PC、数据库、完整交付与验收 | AVA Cloud+ 业务模块开发 |
| [crystal-reports-to-jasper](plugins/crystal-reports-to-jasper/.codex-plugin/plugin.json) | 1 个 Skill：Crystal/RptToXml → JasperReports 7.x JRXML | 独立报表迁移，不要求 Cloud+ 工程 |
| [ava-cr-reports](plugins/ava-cr-reports/plugin.json) | AVA CR 报表助手，包含远程 OAuth MCP 与 ava-cr-reports Skill | 分析、创建、修改和预览 Crystal RPT，交付 RPT/PDF |

Cloud+ 内部保留横向规范，因为建模、前后端、数据库属于同一对象的开发链路。三个插件无强制依赖；同时使用时通过产物与验证证据交接。AVA CR 助手操作远程平台并交付 RPT/PDF；Crystal → Jasper 插件做 JRXML 迁移，两者用途不同。

AVA CR 报表助手从 `0.4.0` 加入。根市场第三项使用 Agent Plugins 1.0 与远程 HTTPS OAuth。Claude Code、WorkBuddy、Cursor 的分发位于 `clients/`。ChatGPT 网页渠道由 crtools 通过 OpenAI 插件目录提供，详见 [AVA CR 分发说明](docs/AVA_CR_DISTRIBUTION.md)。

## Cloud+ 的三个入口

| 需求 | 入口 |
| --- | --- |
| 围绕一个业务对象，新增或同步字段、集合、枚举和页面 | [implementing-ava-cloud-business-object](plugins/ava-cloud-plus-devkit/skills/implementing-ava-cloud-business-object/SKILL.md) |
| 多对象业务流程、跨对象事务或包含数据库落地的完整交付 | [delivering-ava-cloud-plus-feature](plugins/ava-cloud-plus-devkit/skills/delivering-ava-cloud-plus-feature/SKILL.md) |
| 已明确某一层的局部修改 | 直接进入下表对应专用 Skill |

纵向入口把同一个对象串起来，不要求每次走完所有阶段：

```text
XML 模型/字段/关系
  → Java BO / 集合 / 枚举
  → App/Svc Repository / REST / Resolver
  ↔ TS api / borep / DataConverter / BOFactory
  → Application / IView / PC View
  → Console / Mapping / Navigation / 语言资源
  → 按范围验证保存、重载与页面回显

XML / 制品 → 数据库结构与 BO 元数据（按需且需授权）
```

[单对象纵向对照](plugins/ava-cloud-plus-devkit/skills/implementing-ava-cloud-business-object/references/object-trace.md) 具体解释字段名、列名、属性元数据、枚举传输值和页面绑定的关系。

## 横向 Skill

| Skill | 职责 |
| --- | --- |
| [generating-ava-cloud-business-objects](plugins/ava-cloud-plus-devkit/skills/generating-ava-cloud-business-objects/SKILL.md) | 创建、局部更新或校验 Domain XML |
| [generating-ava-cloud-code](plugins/ava-cloud-plus-devkit/skills/generating-ava-cloud-code/SKILL.md) | 隔离生成候选并按真实模型增量合并 |
| [ava-cloud-plus-backend-development](plugins/ava-cloud-plus-devkit/skills/ava-cloud-plus-backend-development/SKILL.md) | Java BO、规则、Logic、仓储、REST、资源与测试 |
| [ava-cloud-plus-frontend-development](plugins/ava-cloud-plus-devkit/skills/ava-cloud-plus-frontend-development/SKILL.md) | api、borep、bsapp 与 bsui/c PC 页面 |
| [evolving-ava-cloud-plus-database](plugins/ava-cloud-plus-devkit/skills/evolving-ava-cloud-plus-database/SKILL.md) | ds、dsJar、sql、bobas ds/init 与后置核验 |
| [verifying-ava-cloud-plus-feature](plugins/ava-cloud-plus-devkit/skills/verifying-ava-cloud-plus-feature/SKILL.md) | 汇总完整功能必要证据，判断通过、部分通过或失败 |

报表插件独立提供 [converting-crystal-reports-to-jasper](plugins/crystal-reports-to-jasper/skills/converting-crystal-reports-to-jasper/SKILL.md)，包含其全部转换规范与 JRXML 模板。

## 安装与旧版迁移

从 `0.3.0` 开始，注册或刷新同名 marketplace，然后按需安装：

```powershell
codex plugin marketplace add cyitianyou-agent/ava-cloud-plus-devkit --ref main
codex plugin add ava-cloud-plus-devkit@ava-cloud-plus-devkit
codex plugin add crystal-reports-to-jasper@ava-cloud-plus-devkit
```

第二个安装命令仅供需要报表迁移的用户。已有 marketplace 时使用 `codex plugin marketplace upgrade ava-cloud-plus-devkit` 刷新 Git 快照，再安装所需插件并新建任务。

旧 Cloud+ 插件标识保持不变，但 `0.3.0` 起不再包含报表 Skill。原报表 Skill 名称不变，所属插件变为 `crystal-reports-to-jasper`；不要继续使用旧插件命名空间定位它。`0.2.0` 及更早标签仍采用旧布局。

具体命令、固定版本与本地开发方式见 [安装与更新指南](docs/INSTALLATION.md)。

## 仓库结构与验证

```text
.agents/plugins/marketplace.json
plugins/
  ava-cloud-plus-devkit/
    .codex-plugin/plugin.json
    skills/                         # 8 个 Cloud+ Skill
    LICENSE
  crystal-reports-to-jasper/
    .codex-plugin/plugin.json
    skills/                         # 1 个独立报表 Skill
    LICENSE
  ava-cr-reports/                    # 标准插件清单、远程 OAuth MCP 与 Skill
clients/                            # 各独立宿主插件与专属索引
sources/ava-cr-reports/              # 可信主仓交接内容与 provenance
scripts/                            # 市场/插件校验、版本维护与回归测试
docs/                               # 开发流程、安装与发布说明
VERSION                             # 所有插件的统一发布版本
CHANGELOG.md
```

插件内资源只引用同插件文件；可选跨插件协作通过任务结果交接。已确认事实、已读规范和未失效构建证据在阶段间复用，局部任务不扩大为全链路任务。

```powershell
python scripts/validate.py
python -m unittest discover -s scripts/tests
```

只有准备发布时才运行 `python scripts/bump_version.py X.Y.Z`，一次同步 `VERSION` 与全部插件 manifest。详见 [开发流程](docs/DEVELOPMENT_WORKFLOW.md)、[贡献指南](CONTRIBUTING.md) 与 [发布指南](docs/RELEASING.md)。

## 许可证

[MIT](LICENSE)。原有两个插件各自携带许可证文件；新增来源内容的维护与来源信息见 provenance。
