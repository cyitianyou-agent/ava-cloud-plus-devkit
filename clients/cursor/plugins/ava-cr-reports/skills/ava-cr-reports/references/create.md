# 从描述、截图或文档新建

整理目标纸张、区域、重复明细、分组汇总、页眉页脚、参数、图片和子报表。用cr_get_source_schema取得真实结构，必要时少量cr_query_source核对数据。截图说明布局，不证明库中存在同名字段。

先用工具核实字段、主外键和主子关联，再补问尚未确定的业务口径；表名、技术参数与连接方式由Agent组织。用户未指定纸张/字号/精确宽度时，按用途做合理初版并预览。已有截图和上下文能确定的内容直接沿用。

优先cr_build_rpt的dataSets + actions：

- dataSets声明alias、sourceId、configVersion和最终sql。原生SQL参数用parameters声明当前Schema要求的名称、类型和值。
- 明细表用addTable；columns给列name/title/field/width。字段按实际别名引用，如`{Command.ItemCode}`。
- 几何单位twip，字号pt。页面先设，再创建依赖页宽的表格。中文字体选节点可用字体，不假设开发机字体已安装。
- 静态图片用imageFileId；已有报表的图片用工具返回的imageSource，保留其真实scope和name。动态图像另设properties.imageFormula，仍需设计时图片。

Logo仅在截图内时，先核对是否有可直接引用的真实图片素材，或在当前环境能读取截图时裁取真实Logo并上传；不能凭截图虚构imageFileId或重绘成另一Logo。无法取得可用素材时只补问原图。

一级子报表使用subreports声明name、section、几何及自身dataSets；按返回/契约的子作用域编排actions。主报表页面设置一次，子表头可用$reportHeader、明细$details。字段关联links与外部同名参数是不同机制，按真实业务选择。

跟随buildId和nextAction到产物；delivery可携带已知业务参数串联预览。只有generationMode=fromScratch才说明是从SDK空白创建，模板副本不能称从零生成。

中间阶段可能同时返回buildId与versionId：执行最外层nextAction指向的续接；只有它明确useResult/followResult时，才跟随result.nextAction。保留已完成的数据集和版本。创建来源看generationMode，内部布局mode描述当前处理阶段，不能据此重新生成基础RPT。

高阶XML入口按需读取authoring-full、report/model Schema及具体示例。只有取得完整所需定义和资源，才做独立重建。能够提取原图不意味着已经保留原参数、公式和子报表；确需重建时逐项盘点。

示例提供构造方法，不提供客户数据库事实。缺字段或关系可向用户询问并展示SQL草稿；不为证明工具能工作编造业务数据或固定单号。
