---
name: implementing-ava-cloud-business-object
description: Use when 围绕单个 AVA Cloud+ 业务对象新增或同步跨层字段、集合、枚举与页面能力，或追踪该对象从 XML 到 Java、TypeScript 和 PC 应用的完整链路；单层局部修复使用对应开发 Skill。
---

# 贯通单个 AVA Cloud+ 业务对象

以一个根业务对象及其子孙集合为单位完成需求，把横向规范连接为同一条对象链。用户要求实现时持续完成受影响层；用户只要求分析或审阅时输出链路与缺口，不自动改代码或连接数据库。

```text
Domain / Model / Property / RelatedBO
       ↓ 模型、字段与主子键
Java BO 接口 / 实现 / 集合 / 枚举
       ↓ 查询保存与序列化
App / Svc Repository → DataService / Resolver
       ↕ 请求、响应与传输值
TS api → borep / DataConverter / BOFactory
       ↕ 类型、枚举与具体对象
Application / I...View → PC View
       ↓ 功能入口
index / Console / Mapping / Navigation / 语言资源

XML / 制品 → 数据库结构与 BO 元数据（范围内且已授权时）
       ↳ 保存 → 查询重载 → 页面回显的业务验证
```

箭头表达依赖，不要求每个节点都修改。只增加一个普通属性时，不新增 Repository 方法、REST 端点或 Application；没有子表、Choose、Link 或自定义服务需求时，不生成这些能力。

## 与其他入口的关系

- 单对象跨层新增、改字段/枚举、查漏项：使用本 Skill，按需要进入本插件的横向规范。
- 多对象流程、跨对象事务或包含部署的完整交付：由 `delivering-ava-cloud-plus-feature` 管理整体目标，本 Skill 作为其中对象级工作单元。
- 单层规则、控件或布局修复：直接使用后端或前端 Skill，不为本 Skill 重新走全链。
- 单对象任务无需先后加载两套编排；沿用已有需求、模型确认和验证证据，不创建额外交付文档。

## 先定位对象，再确定增量

从用户指定对象、当前 XML 或会话已有事实确定根模型、对象 code、表映射、对象类型和集合层级。区分 `Domain.ShortName`（模块简称）、`BusinessObject.ShortName`（对象 code）与 `Model.Mapped`（表），不能用其中一个替代其他身份。

只为本次变化建立简短的对应关系：`XML 属性 → Java 元数据/类型 → 传输属性/值 → TS 属性/类型 → UI 用途`。已确认的关系直接复用；不要求盘点整个模块所有对象。完整字段、枚举及集合示例见 [单对象纵向对照](references/object-trace.md)，按涉及内容读取。

## 按对象推进实现

| 当前对象发生的变化 | 同步与检查 | 需要时读取的权威规范 |
| --- | --- | --- |
| 新对象、字段、键、索引或集合关系 | 确认 XML 真实增量；保留历史映射与用户已有改动 | [模型 Skill](../generating-ava-cloud-business-objects/SKILL.md) |
| 需要标准骨架 | 隔离生成候选并最小合并；已有少量成员可直接同步 | [生成 Skill](../generating-ava-cloud-code/SKILL.md) |
| Java 属性或集合 | 接口、属性常量、`IPropertyInfo`、`@DbField`、getter/setter、初始化与父子关联一致 | [后端 Skill](../ava-cloud-plus-backend-development/SKILL.md) |
| 对外查询保存或返回类型 | App 接口类型、Svc 具体类型、Repository、REST 和 Resolver 匹配 | [仓储与 REST](../ava-cloud-plus-backend-development/references/repository-and-rest.md) |
| TS 属性或枚举 | api 与 borep 同步；自定义枚举检查 `convertData` / `parsingData`；新对象检查工厂 | [前端 Skill](../ava-cloud-plus-frontend-development/SKILL.md) |
| 页面能力 | Application 使用 Repository，View 使用事件和 `I...View`；新入口按需注册 | [Application 契约](../ava-cloud-plus-frontend-development/references/bsapp-layer.md) |
| 结构或初始化落地 | 按已授权范围执行并核验；已有字段演进不能只看 `ds` 退出码 | [数据库 Skill](../evolving-ava-cloud-plus-database/SKILL.md) |

先稳定本对象的字段、集合和传输契约，再实现依赖它的页面。仅命中某个问题时读取对应条目，不一次打开表中全部文档。每个文件由其横向规范约束，本 Skill 不复制或重新定义主键、枚举编码、事务和 UI 骨架。

## 两个最易漏的闭环

**枚举闭环**：`XML DeclaredType → Java 枚举/序列化 → TS api 枚举 → DataConverter 双向转换 → BO 属性 → 控件选项/语言项`。区分 TS 枚举数值、REST 传输值与数据库存储值，不假定三者相同。框架已支持的枚举直接复用，不重复添加转换；自定义转换保留 `super` 回退。

**应用闭环**：`Repository 查询结果 → 工厂创建具体 BO → Application.show... → View 绑定 → View 事件 → Application → Repository 保存 → 重载回显`。同时检查实际需要的 `index.ts`、Console、服务 Mapping、PC Navigation 和语言资源；已有稳定 ID 不因生成而变化。只读对象不凭空增加保存功能。

## 完成与验证

把本轮对象增量一次性落到相关文件后执行最小充分构建，复用未失效结果。针对风险验证可观察行为：普通字段保存重载值一致；自定义枚举收发与回显一致；子孙集合在切换父行、保存和重载后归属正确。必要运行环境缺失时明确未验证，不用编译通过替代业务结果。

独立对象任务简要报告对象、实现位置、语义增量、验证和剩余项；整体交付中直接把这些证据交给现有契约，不再重建验收矩阵。完整功能的最终判定由 `verifying-ava-cloud-plus-feature` 汇总；只有局部代码同步的任务不额外加载最终跨层验收。
