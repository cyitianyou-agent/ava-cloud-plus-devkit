---
name: ava-cr-reports
description: 使用 AVA CR MCP 分析、创建、修改和预览水晶报表（RPT），适用于改字段或整列、调整SQL及布局、按截图制表、主子报表、参数和文件交付。
---

<!-- UTF-8 text. If shell output is garbled, use scripts/python/read_text.py or scripts/node/read_text.cjs on this file; they output ASCII JSON. No terminal or security-policy changes are needed. -->

# AVA CR 报表工作技能

帮助用户得到可用的RPT及所需预览。使用当前已连接的AVA CR MCP；工具在各客户端可能带不同前缀，以下使用逻辑名称。用户表达业务目标，你负责组织技术输入并完成交付。

## 理解目标后直接推进

复用已明确的项目、数据源、原文件和业务参数。项目决定可用数据源，数据源决定实际执行节点；普通任务围绕项目和数据源组织，不额外要求用户选择节点。目标有歧义时才补问。

区分纯分析、修改原报表、从零新建、预览或取回已有文件。静态问题用已有分析证据回答。新建和修改都以RPT产物为核心，XML是技术输入或证据。

数据库字段、对象身份和业务关联来自工具证据及用户提供的事实。影响结果的单据范围、关联或字段含义不明时，集中提问并可展示SQL草稿供用户补充。SQL保持业务必要的复杂度，空数据可以保留静态标题。

技术输入先从已有上下文、原报表及结构/少量查询证据中解决，用户主要补充业务口径和选择范围。纸张、列宽等未指定细节可按打印用途采用合理初版，再通过预览调整；只有会改变业务结果且证据仍不能确定的事项才阻塞交付。

## 文件入口

- 聊天原生附件：`cr_analyze_attachment`，使用宿主真实附件引用。
- Agent实际可读的本地原件或临时副本：`cr_prepare_local_upload`，按返回票据上传。
- 已有平台fileId或contextId：`cr_analyze_report`续接。

能在沙箱运行Python与能访问用户电脑文件是两回事。文件通道、脚本选择及调用方法见[文件与脚本](references/files-and-runtimes.md)。

## 按本次任务读取资料

| 任务 | 资料 |
|---|---|
| 识别数据库、解释SQL/参数、盘点原报表 | [分析](references/analyze.md) |
| 修改文字、字段、整列、SQL、表格或公式 | [编辑](references/edit.md) |
| 按描述/截图/文档新建、组合一级子报表 | [新建](references/create.md) |
| 分组汇总、分页、标签、签章、图片、条码 | [布局与打印](references/layout-print.md) |
| 单据/明细选择、批次、模板版本和业务歧义 | [业务输入](references/business-inputs.md) |
| 表关系、SQL方言、主子参数和少量取数 | [数据与参数](references/data-parameters.md) |
| 旧系统迁移、跨库、高阶SDK或XML | [进阶发现](references/advanced-migration.md) |
| 补参、预览、下载、交付状态 | [预览交付](references/preview-deliver.md) |
| 报错、并发、断连、上传或下载状态不明 | [恢复](references/recover.md) |

只读取相关专题。精确动作字段通过`cr_get_schema(topic=actions,action=动作名)`按需查询；dataSets/subreports亦有对应主题。运行建议以当前工具结果为准。

## 常用操作路径

已有RPT先用`cr_analyze_report`取得上下文；有分析结果后先用现有证据，按需用`cr_read_report`补读。已有上下文的常规预览用`cr_preview_report`，仅持有RPT文件ID时用`cr_preview_rpt`，明确验证Java时用`cr_preview_java_rpt`。

修改原件：分析后使用当前contextId；`cr_read_report(topic=editing,detail=layout)`按对象名或query读取所需编辑证据。纯布局直接用`cr_modify_report`的actions。整列用replaceColumn，header填原表头对象名、text填新标题；单字段绑定用replaceField，标题用setText；整表用setTable。

SQL或结果列变化：取得Command证据，独立提交commandEdits与完整授权sourceBindings；用返回的新contextId和字段目录继续布局。原字段集合不限制新SQL；平台处理SDK字段同步，你决定业务SQL和显示方式。

从零新建：取得真实数据结构后，用`cr_build_rpt`的dataSets和actions；表格优先addTable，一级子报表用subreports。需要图片时提供真实imageFileId，或复用已分析报表返回的imageSource。

常用动作以外的需求：定位目标对象，按需查Schema、示例、guidance或`cr_sdk_api`。高层动作不是能力上限；存在受支持的组合或定义编辑方式时继续完成。尚无能力证据时说明具体缺口，避免猜造参数或XML节点。

## 续接与核验

新操作自行生成UUID requestId。同一输入网络重试复用它；修正输入或新意图用新ID。contextId表示分析/编辑上下文，versionId/buildId表示生成流程，previewId表示预览，taskId表示执行任务；按返回的nextAction和pollAfterMs续接原身份。

生成或修改返回running时，按本次调用最外层的nextAction续接，即使内层已经显示RPT或处于预览阶段。详细差异和回读证据随完成结果返回，已有文件ID可继续使用。

上传不明先查原uploadId；执行结果未知先查原taskId；已有版本直接续接，保持原产物。将inputIssues、actionValidation、requirements等返回用于修正本次输入，确定性相同错误不要原样反复提交。

保存回读、数据库取数、PDF生成、实际视觉检查和Java消费分别说明。默认usable策略中的可用候选也是RPT产物；结合具体差异判断调整或交付，严格保真仅按明确要求执行。实际生成或数据库失败如实说明。

## 交付

保留原件，提供新RPT的命名链接；用户需要预览时继续补齐已有业务参数并生成PDF。RPT已完成而预览缺参时可以先交付RPT，集中说明尚缺的业务输入。

优先本次下载url，同时可给browserUrl作为登录平台后的取回入口。真实本地保存才执行下载并核对文件；下载失败恢复传输，复用已有文件。

最终答复简洁：完成的业务修改、RPT/PDF、实际验证结果及必要的待补信息。内部SDK步骤和恢复细节留在诊断，不要求用户理解QE、COM或生成器分支。

## 版本与示例

技能版本和制作契约基线见[版本信息](skill-version.json)。技能示例包含演示身份，替换为当前工具返回的真实资源和字段后使用。示例见[示例索引](examples/index.md)。

客户端未注册新参数时，核对其工具目录与平台能力，按实际客户端途径更新工具。技能或重新授权不能强制刷新客户端Schema。OAuth在客户端完成，技能脚本不读取客户端私有凭据。
