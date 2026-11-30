# 进阶能力与迁移

使用时机：高层动作未直接覆盖，或将旧打印流程、跨数据库SQL迁入CR。

## 能力发现

定位要改变的真实对象和业务效果，先看是否可用已有动作组合；需要精确规格时查询cr_get_schema(topic=actions/action=...)，数据集及子表有各自主题。cr_get_example可取grouped、pagination、subreport-parameters、picture等示例，替换其演示SQL和资源。

确需高级定义时，读取相关authoring-full/editing-full、report/model规格，并按需cr_sdk_api查实际节点SDK类型、属性、签名和枚举。沿taskId取得结果并复用。同一工具可能分页，沿nextOffset补齐相关范围。

完整XML需要真实完整模型、Model/Ref及资源；高级定义按实际受支持入口提交。图表、交叉表等静态读取覆盖不足不证明报表损坏，也不证明都能高层编辑。尚未实测的动作如实标注，不编造XML节点、fileId属性或任意命令执行入口。

## 旧系统与跨库

还原旧系统的查询、控件绑定、公式、格式事件、临时数据、调用参数和选行范围。Access Forms!、DLookup和VBA等需要转成明确SQL/参数或布局行为。只看截图或RecordSource可能漏掉签名、字号调整和版本分支。

区分运行模板与参考样稿；有文件名不代表实际调用它。Word表单域填充、DOCX合并和预览服务配置属于其他引擎，不能直接当成CR MCP功能。长篇可编辑文档是否保留Word属于业务维护选择，不是CR绝对无法排版。

同数据库改SQL、换连接和跨数据库迁移是不同任务。跨库时Agent可协助转换方言、函数及公式，再用真实目标结构和数据验证；按当前migration契约选择入口，不把普通commandEdits路径无条件套到所有迁移。

.NET SDK生成、编辑和保存RPT，Java用于消费或验证同一文件。单主报表JDBC Command的双端原生参数证据，不自动扩展到所有复杂子报表或所有SDK版本。按实际请求选择验证层级，无需让用户选择Windows/Java生成器。
