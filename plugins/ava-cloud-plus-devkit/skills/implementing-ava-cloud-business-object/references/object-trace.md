# 单对象纵向对照

本文件用于把同一个对象或字段在各层的表示对应起来。示例采用虚构的 `Sample` 简单对象、`Note` 普通字段、`SampleStatus` 自定义枚举字段，以及 List/Edit 能力；不是完整 XML 或可以直接覆盖模块的生成模板。示例中的 `DM` 是已确认的示例模块简称，实际任务仍遵循建模 Skill 的输入门禁。

## 对象身份与普通字段

| 契约 | 示例位置或值 | 如何关联 |
| --- | --- | --- |
| 模块简称 | `Domain.ShortName="DM"` | 用于模块命名，不是 BO code |
| 根模型 | `Model.Name="Sample"`、`ModelType="Simple"` | Java/TS 根对象与模型类型一致 |
| 表映射 | `Model.Mapped="AVA_DM_OSMP"` | Java `DB_TABLE_NAME` 和数据库实际表对齐，按项目约定解析变量 |
| 对象 code | `BusinessObject.ShortName="AVA_DM_SAMPLE"` | Java `BUSINESS_OBJECT_CODE`、TS `BO_CODE_SAMPLE` 和工厂注册一致 |
| 模型引用 | `BusinessObject.MappedModel="Sample"` | 指向根 `Model.Name` |
| 根主键 | `ObjectKey` | 简单对象按模板保留；不能给主数据或单据套用该键 |
| 字段定义 | `Property.Name="Note"`、`Mapped="U_Note"`、`DataType="Alphanumeric"`、`EditSize="100"` | 属性身份与数据库列名是两件事 |
| Java 属性 | `PROPERTY_NOTE_NAME="Note"`、`IPropertyInfo<String>`、`getNote()/setNote()` | `@DbField` 映射到 `U_Note`，序列化名称与现行服务契约一致 |
| TS api | `ISample.note: string` | 对外小驼峰属性契约 |
| TS borep | `Sample.PROPERTY_NOTE_NAME="Note"`、`note` getter/setter | 属性元数据沿用传输映射名，setter 委托 `setProperty()` |
| PC View | 绑定 `note` | 使用 TS 对象属性，不把列名 `U_Note` 当绑定路径 |

单纯新增 `Note`，通常同步 XML、Java 接口/实现、TS api/borep；用户需要展示或编辑时才增加控件和语言资源。标准 fetch/save 已存在时不新增远程方法。代码同步不意味着已执行数据库落地。

新对象复制模板保留全部强制字段；示例表只列追踪所需字段。主数据、单据和行表键由 [业务对象规则](../../generating-ava-cloud-business-objects/references/business-rules.md) 决定，不从本示例推导。

## 从枚举定义追到保存重载

新增自定义状态 `emSampleStatus` 时，逐项确认以下实际契约：

| 层 | 本对象需要的内容 |
| --- | --- |
| XML | `SampleStatus` 的 `DeclaredType="emSampleStatus"`、映射、类型与长度能表达实际持久化值 |
| Java `data` | 枚举成员及既有编码/序列化方式；不可随意改已保存值对应的枚举含义 |
| Java BO | getter/setter 与 `IPropertyInfo<emSampleStatus>` 使用同一枚举，默认值有业务依据 |
| REST | 核对响应和请求实际使用字符串、数值还是项目自定义编码，不从 TS 序号猜测 |
| TS `api/Data.ts` | 定义相同业务语义的公共枚举；BO 接口的 `sampleStatus` 使用该类型 |
| TS `borep/bo/Sample.ts` | 属性常量 `PROPERTY_SAMPLESTATUS_NAME` 与元数据名一致，getter/setter 保持枚举值 |
| TS `borep/DataConverter.ts` | 对本 BO 和属性匹配，发送和接收方向成对处理；其他属性回退 `super` |
| PC View 与语言 | 控件使用枚举选项与当前属性值，实际展示的每个成员有语言项 |

若已核实服务使用成员名字符串，典型往返是：

```text
控件选中 PROCESSING
  → TS emSampleStatus.PROCESSING
  → convertData：ibas.enums.toString(...) → "PROCESSING"
  → Java 按已确认的序列化契约接收并保存
  → 查询返回 "PROCESSING"
  → parsingData：ibas.enums.valueOf(...) → emSampleStatus.PROCESSING
  → 控件回显对应选项与中文文案
```

数据库可能使用不同存储编码，必须核对 Java 映射，不能据上图断言数据库保存 `"PROCESSING"`。代码形态见 [DataConverter 规范](../../ava-cloud-plus-frontend-development/references/borep-layer.md#九dataconverter)。普通字符串、数字、日期和框架已经支持的枚举不添加重复转换。若字段在子对象上，匹配该子对象的类型和属性，不误匹配根对象。

仅检查枚举定义存在或 TypeScript 编译通过，会漏掉单向转换、错属性匹配、后端传输值变化以及语言项缺失。新增成员至少检查一个非默认值的发送、解析和回显；必要环境不可用时报告未运行部分。

## 查询、保存与页面应用

| 方向 | 链路与检查点 |
| --- | --- |
| 服务端类型 | `IBORepository<Module>App` 使用 BO 接口，Svc/REST 使用具体可序列化类型，Repository 同时实现两套契约 |
| 请求入口 | TS Repository 的 fetch/save 或自定义远程方法与真实端点、参数及返回类型匹配 |
| 结果恢复 | `DataConverter` 通过 `boFactory` 创建 `Sample`，不是把所有响应当普通 JSON |
| 查询显示 | List/Edit Application 调用 Repository，处理结果并调用 `I...View.show...` |
| 事件回传 | View 触发事件，Application 在 `registerView()` 绑定处理函数；参数类型、集合/单对象约定一致 |
| 保存重载 | Application 保存并处理错误、busy 和刷新；再查询时字段、枚举和集合没有丢失 |

新对象按实际能力检查注册：

- Java REST 的 Resolver 包含新增根 BO 或 DTO 所需的 JAXB 类型。
- `api/index.ts` 引入接口；`borep/index.ts` 引入实现并注册对象 code 与具体类。
- 功能文件进入 `bsapp` 引用链，Console 注册实际存在的 Function/Application。
- PC `Navigation.ts` 为对应 `APPLICATION_ID` 返回正确 View，ID 唯一且既有 ID 保持稳定。
- 只有需要 Choose/Link/Edit 服务时才创建相应 Mapping，且服务指向真实 Application。
- 页面文本、枚举文案以及需求涉及的初始化关系齐全；普通字段变化不重写模块注册。

代码细节分别查 [仓储与 REST](../../ava-cloud-plus-backend-development/references/repository-and-rest.md)、[API](../../ava-cloud-plus-frontend-development/references/api-layer.md)、[Application](../../ava-cloud-plus-frontend-development/references/bsapp-layer.md) 与 [服务映射](../../ava-cloud-plus-frontend-development/references/bsapp-services.md)，不要求把所有页面骨架读一遍。

## 只有对象具备这些能力时才展开

| 能力 | 纵向约束 | 验证重点 |
| --- | --- | --- |
| 子表 | XML `RelatedBO`、Java 集合 parent、TS 集合所有权和页面集合绑定保持同一层级 | 新增、保存、重载后根键与行号正确 |
| 孙表 | 孙项 `ItemId` 指向父行 `LineId`；Java Criteria 同时限定根键与父行；TS 不把孙集合提升为根集合 | 切换两个父行时孙项不串行，父键变化后关联仍正确 |
| 规则与跨对象影响 | BO 规则管理本对象同步属性；跨对象持久化遵循 Logic/Repository 的事务与撤销契约 | 正向影响、撤销与失败回滚 |
| 自定义服务或 DTO | 后端方法、序列化类型、TS caller、Repository 和 Application 使用同一契约 | 参数、失败结果、token 与返回类型 |
| 数据库演进 | 使用最终 XML/制品，核验列、键、索引与 BO 元数据；已有列类型变化使用兼容方案 | 不把 `ds` 的补缺能力当作改列、删列或数据回填 |

集合细节见 [Java BO 与集合](../../ava-cloud-plus-backend-development/references/business-objects.md)，运行数据库前读取 [数据库 Skill](../../evolving-ava-cloud-plus-database/SKILL.md)。没有这些变化时不展开对应分支。
