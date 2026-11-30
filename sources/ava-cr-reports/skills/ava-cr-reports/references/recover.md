# 恢复：保留原身份和已完成成果

| 现象 | 核对与下一步 |
|---|---|
| 未授权、authenticate | 在客户端完成OAuth，然后续接原操作；不索要密码/令牌 |
| 工具/参数缺失 | 核对已注册Schema与平台能力；按客户端更新途径刷新。重新授权不保证目录更新 |
| 工具在任务中途消失 | 保留已有fileId/contextId等身份和已完成结果；工具恢复后先查原状态，再继续。客户端发现异常不能等同节点生成失败；当前工具完全不可用时说明具体未完成项，不虚构调用结果 |
| inputIssues | 按返回path/expected修正输入，使用新requestId；不要随意换mode或补空changes |
| actionValidation失败 | 按真实scope/对象/字段及依赖修正完整计划，不靠重复提交改变结果 |
| 上传无回执 | 原contextId续接分析，或cr_upload_rpt/cr_prepare_definition_upload仅传原uploadId查回执；已有fileId继续，未收到时cr_get_upload_ticket(uploadId)续签原上传 |
| 临时票据过期 | 原回执优先；文件已经保存则直接使用，不重复上传 |
| PowerShell TLS宿主凭证不可用 | 依据TLS_HOST_CREDENTIALS_UNAVAILABLE/nativeCode=-2146893042识别；按文件专题用已有且正常验证证书的客户端继续同一传输，不改授权或生成报表 |
| CONTEXT_CHANGED或忙 | 读取原上下文/版本最新状态，按nextAction续接；不重置整个流程 |
| SOURCE_VERSION_CHANGED | 核对同一目标配置变化，重新确认映射；不静默使用别的源 |
| SOURCE_QUERY_FORBIDDEN | 核对项目使用权及目标表/列读取权限；写权限不是拒绝理由，旧节点可能需要升级 |
| 缺sourceBindings | 从当前bindingPlan/requirements补全主子连接映射，保留当前身份 |
| outcomeUnknown、请求超时 | 查询原taskId或相同请求状态；不立即重放SQL/SDK操作 |
| SDK错误 | 获取阶段、错误码、关联ID和当前恢复提示；对具体原因处理，确定性相同错误不原样重试 |
| 表头候选不唯一 | 用编辑视图候选、位置和业务含义指定header，保留邻列 |
| 生成成功但缺预览参数 | 复用上下文参数，集中补剩余项，继续原preview/version |
| 大量定义差异 | 读取摘要及相关差异，区分格式归一化和内容丢失；检查已有候选及预览 |
| 下载失败或过期 | 确定所指为生成产物还是修改前原件；使用对应fileId重取入口/恢复.part，不用另一文件替代 |
| 文件传输HTTP 401/403 | 先区分上传票据、下载签名与MCP本身。下载401沿原fileId刷新入口，上传401沿原uploadId检查票据；403核对相应权限。只有MCP明确要求认证才处理客户端OAuth |

错误后的决定依据是原异常和返回建议，不是猜测“换个库/上传/重建就好”。同一修正方向无新证据仍失败时，保存错误证据并说明平台缺口；不无限循环。

轻量状态只需目标项目/源、fileId/contextId/versionId/buildId/previewId/taskId、已知参数、上次错误和文件通道。可保存在任务目录；敏感票据另存受控临时文件，用后删除，不进分发包或会话普通说明。
