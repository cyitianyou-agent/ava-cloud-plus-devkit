# 预览和文件交付

用户要求预览时，用原版本和已有参数执行；主子表所需的剩余业务输入集中询问一次。按previewId/taskId及pollAfterMs续接，生成RPT成功后不因缺参重新构建。

已有报表上下文用`cr_preview_report`；只有RPT文件ID时用`cr_preview_rpt`。明确需要验证Java时用`cr_preview_java_rpt`。

业务参数已知时，可在最终布局修改或新建请求中携带`delivery.preview=true`及`delivery.parameters`串联生成和预览。SQL字段同步之后仍需布局编辑时，先完成SQL步骤，在最终布局步骤再带delivery；纯分析或用户只要RPT时无需预览。串联请求处于running时按最外层nextAction继续原buildId或versionId；返回缺参时按preview.nextAction只补预览。

分别记录：已生成RPT、保存回读、Windows实际取数/PDF、视觉检查、Java打开/实际导出。PDF存在不代表布局已检查；静态回读不代表数据正确。用户没有要求Java时，不额外扩大验证范围。

产物可用时先交付；预览未完成说明具体缺什么。候选差异结合内容和目标判断，不用数百项原始差异淹没用户，也不隐瞒实际缺失的重要内容。

## 按需查看版面

从零新建、按截图还原或调整表格/子报表版面时，预览后查看关键页，核对表头与明细间距、列宽、换行、图片及子报表边界。优先使用宿主已有的PDF查看能力。只调整取数且未要求版面验收时，不必额外渲染全部页面。

需要PNG供查看且环境已有Poppler时，可用随包脚本；选择当前Python或Node环境即可：

```sh
python3 /skill/scripts/python/pdf_preview.py /work/preview.pdf /work/visual --pages 1 --max-size 1600
node /skill/scripts/node/pdf_preview.cjs /work/preview.pdf /work/visual --pages 1 --max-size 1600
```

脚本从PATH找`pdfinfo`和`pdftoppm`；已有工具不在PATH时用`--pdfinfo`、`--pdftoppm`指定绝对路径。输出独立子目录及JSON中的images路径，随后用宿主图片查看工具实际查看。`status=rendered`仅证明生成PNG，`visualInspection=false`提醒尚未完成目视检查。`unsupported`表示缺少渲染工具，可改用宿主查看器；无需为此反复切换脚本或重新生成RPT。

## 下载

网页交付使用命名url，并可同时提供browserUrl登录取回；browserUrl仍受当前权限和文件保留期限约束。链接就绪不等于已经保存到用户电脑。

确需同时给用户链接和保存本地时，每个fileId取一次URL响应即可，复用其中url/browserUrl及大小、SHA256；purpose是用途提示，无需为userDownload与localSave分别取票。检查实际响应是否含browserUrl；有则直接复用，没有也可交付已有url或实际本地文件路径。能在运行时直接接收MCP结果时，首次取下载入口也在该运行时完成，保留完整响应后交给随包脚本，减少工具面板与脚本之间重复交接。过期或权限问题仍按原fileId恢复。

本地下载脚本接收cr_download_file原始URL响应（含file.size和file.sha256），从stdin或受控文件输入。下载到.part，校验大小和SHA256后更名。脚本不接收网页登录HTML作为成果；校验失败保留明确失败状态。

URL过期时为原fileId重新取得下载入口；文件已清理和签名过期是不同情况。网络/TLS/代理失败先定位文件出口，保持证书校验。下载问题不重放数据库或重新生成RPT。

最终示例：

> 已将数量列替换为已清数量，保留原图和子报表。下载：新RPT、预览PDF。已完成保存回读及PDF检查。

若未实际检查PDF，则改为“PDF已生成，尚未核对版面”；缺业务参数时明确缺项。不要把后台警告写成无法交付，或把未生成的文件宣称成功。
