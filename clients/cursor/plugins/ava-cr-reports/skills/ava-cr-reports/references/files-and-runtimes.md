# 文件通道与脚本使用

## 选择一次，沿任务复用

聊天附件优先server通道；只有真正可读原文件/临时副本才本地直传。脚本不连接MCP、不登录、不读取OAuth配置。工具返回票据后，取其中原始ticket对象给上传脚本；下载给cr_download_file的URL响应对象，内含file.size和file.sha256。

按实际可读文件、可写目录、已装运行时和出口能力选一套；没有固定试用顺序，也无需必跑环境探测。普通业务错误与选择语言无关。只有明确依赖或出口问题才更换实现。

说明是UTF-8文本。终端返回中文乱码时，直接用随包`read_text.py`或`read_text.cjs/.mjs`分页读取；ASCII JSON中的`\uXXXX`保留原中文，Agent可以直接理解，无需反复设置终端编码。PowerShell的ConstrainedLanguage会禁止部分.NET调用，本包PowerShell传输/XML脚本要求FullLanguage；遇到此限制时选已有可执行的Python或Node，保持正常证书校验，不修改执行策略或绕过宿主审批。

所有路径相对本技能目录，使用时解析为实际绝对路径。工作输出放当前授权工作目录，票据文件用后删除。含凭证JSON经stdin/管道传递，不放命令行、聊天答复、Git或最终交付包。

## 脚本表

| 目录 | 环境与依赖 | 提供能力 |
|---|---|---|
| scripts/python | Python 3.9+，标准库 | upload.py、download.py、xml_inspect.py、image_info.py、read_text.py、transfer_input.py |
| scripts/node | Node.js 18+，内置模块 | upload、download、image_info、read_text、transfer_input各有.mjs/.cjs，按当前模块环境选；共享本地实现，无其他运行时依赖 |
| scripts/powershell | Windows PowerShell 5.1或PowerShell 7，FullLanguage | upload.ps1、download.ps1、xml_inspect.ps1；image_info.ps1需要Windows System.Drawing |
| scripts/macos | macOS 12+；系统/bin/bash、curl、plutil、osascript、shasum；XML另需xmllint，图片另需sips | 独立upload.sh、download.sh、xml_inspect.sh、image_info.sh；common.sh仅复用本语言HTTP/JSON处理 |

Python和Node另提供可选`pdf_preview.py`及`pdf_preview.cjs/.mjs`，调用环境已有Poppler将预览PDF转为PNG，供宿主查看；用法及何时需要查看见[预览交付](preview-deliver.md#按需查看版面)。传输、XML和图片脚本不依赖Poppler。

Node没有内置XML解析器，本包不假装支持XML解析：使用MCP的cr_read_report/cr_inspect_xml等，或当前环境已有的可靠解析器。macOS XML脚本提供有限目录，不与Python/PowerShell的完整筛选选项等同。无需安装SDK、Python、Node才能运行macOS.sh。

## 票据与回执：MCP负责身份，脚本负责传输

| 文件和状态 | MCP动作及交接 |
|---|---|
| 本地可读RPT，需要分析 | `cr_prepare_local_upload`声明`executionLocation=localMachine`，按实际Schema提供文件名和已确定的项目/数据源；返回`contextId`、`uploadId`及`handoff.ticket`，直接用内联票据 |
| 本地Logo/完整XML | `cr_prepare_definition_upload(projectId,kind)`准备对应类型的`uploadId`，再`cr_get_upload_ticket(uploadId)`取票；图片的kind按真实格式传png/jpg/jpeg/bmp，不能复用RPT票据 |
| 聊天原生Logo附件 | `cr_prepare_definition_upload(projectId,kind,file)`使用宿主真实附件引用，由平台接收；已取得fileId即用于图片动作 |
| 原上传超时、缺回执或票据过期 | 先续接原`cr_analyze_report(contextId)`，或单独上传用原`cr_upload_rpt(uploadId)`/`cr_prepare_definition_upload(uploadId)`查回执；已有`fileId`直接继续。仍未收到时`cr_get_upload_ticket(uploadId)`取同一上传的新票，再由脚本先GET状态、必要时POST |
| 已有生成RPT/PDF，需要下载 | `cr_download_file(fileId,mode=url)`取得`url`及`file.size/sha256`；签名过期用同一fileId重取，不重新生成 |

这里的参数是交接要点，实际提交以当前注册Schema为准；新操作按要求带requestId。续接/状态工具可能返回等待指引，按原身份和pollAfterMs继续。票据不能证明文件已传输，fileId才是后续平台资源引用。通过MCP取票已使用客户端授权，不需要再写HTTP登录/OAuth脚本。

若工具已经直接返回原始JSON对象，可直接交给传输脚本。若返回MCP的`structuredContent`、`content[].text`或JSON-RPC的`result`包装，可用随包`transfer_input`提取：只识别这些包装及`handoff.ticket`，不从任意业务字段猜票据；多个不同候选、错误响应或缺少字段会拒绝。输出到新建的临时文件，stdout只报告状态，不能把提取后的凭证JSON打印到普通工具日志。输入响应也可能含凭证，同样只在受控工作文件/内存中保存，用完清除。

```sh
python3 /skill/scripts/python/transfer_input.py ticket /work/ticket.json < /work/response.json
node /skill/scripts/node/transfer_input.cjs download /work/download.json < /work/response.json
```

Windows PowerShell下优先用下方的直接文件参数，避免`<`语法及管道编码问题。票据字段和转义由程序处理，不手工拼接token。已有单语言环境可按明确路径取原始对象，无需为了拆包装额外安装运行时。

若宿主支持在执行环境中接收MCP结果，先在该环境调用首次上传准备/取下载入口，完整响应留在同一执行上下文，再通过内存或子进程stdin交给随包脚本。执行结束只回传contextId/uploadId/fileId和成功状态等必要证据；需要跨执行轮次时，先把完整对象写入受控临时文件，避免只打印元信息后丢失票据或URL。下面的`ticket`表示该宿主已取得的原始对象，不要求安装MCP SDK或读取客户端私有配置，票据不会成为OS命令行参数。

```python
import json, subprocess, sys
run = subprocess.run([sys.executable, "/skill/scripts/python/upload.py", "/work/report.rpt"],
                     input=json.dumps(ticket), text=True, encoding="utf-8", capture_output=True)
receipt = json.loads(run.stdout)
```

```javascript
const { spawnSync } = await import('node:child_process');
const run = spawnSync(process.execPath, ['/skill/scripts/node/upload.cjs', '/work/report.rpt'], {
  input: JSON.stringify(ticket), encoding: 'utf8'
});
const receipt = JSON.parse(run.stdout);
```

若首次MCP响应只在工具面板可见、无法安全交给脚本，可用原uploadId在具备工具结果内存交接能力的运行环境取一次票据，再完成传输。这是交接补取，不代表上传失败；已能使用内联票据时直接复用。工具结果尚未落成本地文件，不能声称ticket.json已经存在，也不因此新建上传或要求用户复制凭证。

## 调用示例

路径是示意；先替换技能安装位置及真实输入。以下ticket.json是原始上传票据对象，download.json是下载URL响应，不是整个带content包装的工具消息。

普通调用只需使用脚本和参数说明，无需先读取整份脚本源码。需要排查脚本自身错误时才阅读相关部分。

下面带`<`的示例仅适用于sh/bash/zsh等Shell；PowerShell使用后面的Windows示例。`read_text`的offset从0起、limit按行计；按nextOffset续读。

Python（sh/bash/zsh）：

```sh
python3 /skill/scripts/python/upload.py '/work/报表.rpt' < /work/ticket.json
python3 /skill/scripts/python/download.py '/work/新报表.rpt' < /work/download.json
python3 /skill/scripts/python/xml_inspect.py /work/report.xml --tag Value --limit 20 --offset 0 --text
python3 /skill/scripts/python/xml_inspect.py /work/report.xml --extract-images /work/images
python3 /skill/scripts/python/image_info.py /work/logo.png
python3 /skill/scripts/python/read_text.py /skill/SKILL.md --offset 0 --limit 100
```

Node（sh/bash/zsh）：

```sh
node /skill/scripts/node/upload.mjs '/work/报表.rpt' < /work/ticket.json
node /skill/scripts/node/download.cjs '/work/新报表.rpt' < /work/download.json
node /skill/scripts/node/image_info.mjs /work/logo.png
node /skill/scripts/node/read_text.cjs /skill/references/edit.md --offset 0 --limit 100
```

Windows PowerShell 示例中的 `$skillDir` 使用宿主提供的实际 Skill 目录，附件及票据仍从工作目录读取。

Windows PowerShell选择已有Python时（无需改终端编码）：

```powershell
python (Join-Path $skillDir 'scripts/python/read_text.py') (Join-Path $skillDir 'SKILL.md') --offset 0 --limit 100
python (Join-Path $skillDir 'scripts/python/transfer_input.py') ticket '.\ticket.json' --input '.\response.json'
python (Join-Path $skillDir 'scripts/python/upload.py') '.\报表.rpt' --ticket-file '.\ticket.json'
python (Join-Path $skillDir 'scripts/python/download.py') '.\新报表.rpt' --ticket-file '.\download.json'
```

Windows PowerShell选择已有Node时：

```powershell
node (Join-Path $skillDir 'scripts/node/transfer_input.cjs') ticket '.\ticket.json' --input '.\response.json'
node (Join-Path $skillDir 'scripts/node/upload.cjs') '.\报表.rpt' --ticket-file '.\ticket.json'
node (Join-Path $skillDir 'scripts/node/download.cjs') '.\新报表.rpt' --ticket-file '.\download.json'
```

Python/Node的`--ticket-file`只传本地临时文件路径，文件内容是原始票据/下载对象，不能在参数中直接放凭证。`transfer_input`的kind=download同样支持`--input`。不经Shell管道转码，中文路径和UTF-8 JSON由脚本直接处理。用后清除响应与票据临时文件，保留非敏感的fileId等续接状态。

Windows PowerShell选择本语言脚本时（要求FullLanguage）：

```powershell
Get-Content -Raw -Encoding UTF8 -LiteralPath '.\ticket.json' | & (Join-Path $skillDir 'scripts/powershell/upload.ps1') -path '.\报表.rpt'
Get-Content -Raw -Encoding UTF8 -LiteralPath '.\download.json' | & (Join-Path $skillDir 'scripts/powershell/download.ps1') -path '.\新报表.rpt'
& (Join-Path $skillDir 'scripts/powershell/xml_inspect.ps1') -path '.\report.xml' -tag Value -limit 20 -text
& (Join-Path $skillDir 'scripts/powershell/image_info.ps1') -path '.\logo.png'
```

macOS独立Shell：

```sh
/bin/bash /skill/scripts/macos/upload.sh '/work/报表.rpt' < /work/ticket.json
/bin/bash /skill/scripts/macos/download.sh '/work/新报表.rpt' < /work/download.json
/bin/bash /skill/scripts/macos/xml_inspect.sh /work/report.xml Property 20
/bin/bash /skill/scripts/macos/image_info.sh /work/logo.png
```

## 结果与恢复

上传：先查询票据对应状态，已有fileId直接返回；上传取得最终fileId后才继续素材引用/分析。失败或未知时先查询原uploadId，票据过期不代表已收到的文件消失。

下载：只处理HTTPS签名url响应，不处理browserUrl登录页或base64/text模式。已有同名且哈希一致文件可复用；不匹配最终文件不覆盖。支持.part续传，校验大小/SHA256后更名；校验失败先排查并移走不匹配.part，避免不断校验同一坏文件。macOS中断保留原.part，但未确认完整的本次下载块会删除。

HTTP保持证书校验、不跟随跳转。Python使用标准代理环境；Node支持HTTPS_PROXY/ALL_PROXY和按主机的NO_PROXY（不实现PAC或CIDR规则）；PowerShell使用.NET默认代理；macOS使用curl环境代理。代理配置不一致时核对当前运行环境，不把任一实现的连通性扩大成其他环境已通。

Windows的.NET若在HTTP请求前报“安全包中没有可用的凭证”，或返回`TLS_HOST_CREDENTIALS_UNAVAILABLE`、Win32 nativeCode=`-2146893042`，属于当前宿主的Schannel执行条件问题，不能当作平台401或文件不存在。可以选已有Python/Node对同一入口保持正常证书校验验证一次，成功后沿该客户端继续传输。保留原uploadId/fileId；不改系统策略、不关闭TLS、不遍历所有语言反复试。

HTTP 401/403需要先区分入口：上传状态/传输端点的401使用原uploadId检查或续签票据，403核对上传权限；下载端点的401按原fileId重取下载入口，403核对账号及文件访问权，持续拒绝不反复续签。只有MCP调用本身要求认证时才处理客户端OAuth。文件传输凭证、下载签名和客户端OAuth是不同授权，不能仅凭下载脚本的HTTP状态要求用户重新登录。

XML：Python/PowerShell禁用DTD/外部实体，最多64MiB，输出有界目录；按命名空间的本地标签名筛选，保留id/ref和Ref/path用于跟踪引用，不把Ref当对象副本。文本仅显式请求时读取选中节点，可能含业务SQL，应仅在授权任务内使用。图片提取仅Python提供File/@image；保留原文件和资源引用。图片信息支持常见PNG/JPEG/BMP，其他格式按当前工具与实际解析器能力处理。

stdout输出最终JSON或上传原回执，stderr输出阶段。status=ok或fileReceived且有真实fileId才算相应步骤完成；failed/unsupported需要按具体阶段恢复。详细验证范围见skill-version.json，不能把语法检查当macOS真机或客户端验收。
