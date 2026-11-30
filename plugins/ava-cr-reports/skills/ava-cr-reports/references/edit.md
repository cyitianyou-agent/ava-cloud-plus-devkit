# 修改原报表

先确定修改范围并保留原件。普通编辑沿原contextId，不因重命名或预览失败重新上传。

## 选动作

| 意图 | 优先动作与依据 |
|---|---|
| 改文字 | setText，使用真实文字对象名 |
| 换字段绑定 | replaceField；保留位置和样式 |
| 整列换字段和标题 | replaceColumn；从编辑视图识别表头、明细和边线 |
| 增删、移动、加宽整列 | addColumn/removeColumn/moveColumn/resizeColumn |
| 重排整张表 | setTable；columns使用真实明细和表头对象，members按需要明确旧线框 |
| 新增表或独立内容 | addTable/addText/addField/addImage/addLine/addBox |
| 字体、数值、位置与条件 | setObject/setCondition；按单动作Schema查询可用属性 |
| 公式、筛选、参数 | setFormula/setFilter/setParameter等对应动作 |
| 分组、排序、汇总 | addGroup/setGroup、addSort/setSort、addSummary等 |
| 区域与纸张 | setSection/setArea/setPage；需要新布局时再addSection |

动作精确必填项用cr_get_schema查询。一个动作不足时可以组合；不为凑动作数而拆成多次保存。独立节、装饰线和其他表格不要当作同一张表删掉。

整列动作中，`target`是原明细字段对象名，`header`是原表头对象名，`text`才是新表头文字。例如`target=QtyValue, header=QtyTitle, field={Command.ClosedQty}, text=已清数量`；对象身份来自编辑视图。`addTable/setTable`顶层的`header`则是表头所在区域，`columns[].title`才是显示文字。不要将同名参数在不同动作中的用途混用。

## SQL变化

从topic=sql读取Command证据ID及原SQL；从真实结构核对新字段和关联。独立提交commandEdits、当前contextId、新requestId及完整sourceBindings。绑定覆盖主子作用域，优先复制bindingPlan.state=ready的完整映射；其中scope和connectionKey沿用返回原值，不能按布局actions.scope的索引规则手工拼连接作用域。

得到新上下文和真实字段目录，再提交布局actions。新SQL可以新增、删除或改名字段，旧字段不是禁改约束。若仅新增显示列且数据集已有该字段，直接布局即可。

SQL与布局分开是数据结构与显示的职责，不意味着需要用户选择QE、生成器或SDK路线。平台处理兼容性。用户需要调整SQL时可以协助补充业务规则，而不是盲猜表或堆叠特殊空值逻辑。

## 保留与差异

正常编辑沿原模板保留图片、公式、参数和子报表；连接默认保留，明确换源时按当前受支持策略设置。用户没有要求时不主动清理原列以外内容或改变纸张、字号。

默认usable允许交付通过保存回读及授权目标核验的候选RPT；检查差异对本次业务目标的影响。图片原始尺寸差异、参数默认值变化或格式归一化不能单独推导成生成失败。明确要求strict时遵从相应约束。

同一SQL存在实质差异时，读取平台给出的前后SQL和恢复建议，判断是否满足业务目标；只有空白/格式变化与业务逻辑变化应分开。不要绕过真实未执行或未生成的错误。
