# 示例使用方法

JSON示例是工具调用参数，不是直接可运行的客户任务。所有UUID、evidenceId、对象名称、表名、字段和单号均为演示值；从当前分析与授权数据源替换后使用，requestId每次新意图重新生成。

| 示例 | 使用时机 |
|---|---|
| replace-column.json | 数据集中已存在目标字段时，整列替换及表头联动 |
| command-edit.json + sql-and-layout.json | 第一步变更Command，取得新contextId/字段后再提交第二步布局 |
| table-and-images.json | 从零创建表格、真实图片与已知参数 |
| main-and-subreport.json | 从零组合主表与一级子表，统一同含义参数 |
| grouped.json | 分组、稳定排序和汇总的数据语义；视觉呈现还需相应对象 |
| label.json | 小纸张固定表单，采用节点可用字体和真实素材 |
| selected-lines.json | 按主单+行标识查询少量记录，结果不是直接RPT |
| business-cases.md | 多单据、版本、迁移、恢复的判断例 |

这些请求在制作时按本仓库工具输入契约集中验证，未以虚构演示表执行数据库或生成业务RPT。当前实时Schema存在差异时据其调整。
