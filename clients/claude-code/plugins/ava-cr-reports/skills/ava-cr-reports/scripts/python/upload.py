"""把MCP票据JSON从stdin读入，上传本地文件；只在stdout输出最终JSON回执。

用法：python upload.py /absolute/path/logo.png < ticket.json
使用Python标准库、默认代理和真实证书校验；不接收命令行令牌、不关闭TLS。
"""
import json
import mimetypes
import os
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, target):
        raise RuntimeError("上传端点发生跳转；保留原uploadId查询回执，不转发凭证。")


def transfer(ticket, path):
    receipt = ticket.get("receipt", {})
    if receipt.get("fileId") and receipt.get("transfer", {}).get("fileConfirmed"):
        # 已收到的文件不依赖临时票据有效或本地源文件仍存在，也不重复访问网络。
        return {"uploadId": ticket["uploadId"], "fileId": receipt["fileId"], "status": "fileReceived"}
    target = urllib.parse.urlsplit(ticket["uploadUrl"])
    upload_id = str(uuid.UUID(ticket["uploadId"]))
    if (target.scheme != "https" or target.username or target.password or target.query or target.fragment
            or not target.path.endswith("/api/v1/client-uploads/" + upload_id)
            or ticket["uploadUrl"] != ticket["statusUrl"]):
        raise ValueError("需要原MCP响应的固定HTTPS上传票据。")
    expires = datetime.fromisoformat(ticket["expiresAt"].replace("Z", "+00:00"))
    if expires.tzinfo is None or expires <= datetime.now(timezone.utc):
        raise ValueError("票据已过期；先查原uploadId，文件未收到时才续签。")
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=context))
    headers = {"Authorization": "Bearer " + ticket["uploadToken"]}
    print("阶段：查询原上传回执", file=sys.stderr, flush=True)
    request = urllib.request.Request(ticket["statusUrl"], headers=headers, method="GET")
    with opener.open(request, timeout=10) as response:
        saved = json.loads(response.read(1024 * 1024))
    if saved.get("fileId"):
        return saved
    kind = ticket.get("acceptedKind", "rpt")
    extension = os.path.splitext(path)[1].lower().lstrip(".")
    if extension not in {kind, "jpeg" if kind == "jpg" else kind, "jpg" if kind == "jpeg" else kind}:
        raise ValueError("文件扩展名与原上传请求的acceptedKind不一致。")
    size = os.path.getsize(path)
    if size < 1 or size > ticket["maxFileBytes"]:
        raise ValueError("文件大小超出原上传请求限制。")
    boundary = "crtools-" + uuid.uuid4().hex
    # 文件名固定，不让引号、换行或本地路径进入multipart头；服务器按内容校验文件。
    filename = "upload." + extension
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    prefix = ("--" + boundary + '\r\nContent-Disposition: form-data; name="file"; filename="'
              + filename + '"\r\nContent-Type: ' + content_type + "\r\n\r\n").encode("ascii")
    suffix = ("\r\n--" + boundary + "--\r\n").encode("ascii")

    def chunks():
        yield prefix
        with open(path, "rb") as source:
            while True:
                block = source.read(65536)
                if not block:
                    break
                yield block
        yield suffix

    headers.update({"Content-Type": "multipart/form-data; boundary=" + boundary,
                    "Content-Length": str(len(prefix) + size + len(suffix))})
    print("阶段：上传文件流", file=sys.stderr, flush=True)
    request = urllib.request.Request(ticket["uploadUrl"], data=chunks(), headers=headers, method="POST")
    with opener.open(request, timeout=180) as response:
        result = json.loads(response.read(1024 * 1024))
    if not result.get("fileId"):
        raise RuntimeError("HTTP已返回但尚无fileId；查询原uploadId，不新建上传。")
    print("阶段：已取得fileId", file=sys.stderr, flush=True)
    return result


if __name__ == "__main__":
    # Windows重定向默认编码可能为GBK；票据和最终JSON统一UTF-8。
    sys.stdin.reconfigure(encoding="utf-8-sig")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        if len(sys.argv) == 2:
            data = sys.stdin.read(1024 * 1024 + 1)
        elif len(sys.argv) == 4 and sys.argv[2] == "--ticket-file":
            # Windows PowerShell管道编码可能与UTF-8不同，直接读取文件不经过终端转码。
            with open(sys.argv[3], encoding="utf-8-sig") as source:
                data = source.read(1024 * 1024 + 1)
        else:
            raise ValueError("expected_path_and_optional_ticket_file")
        if len(data) > 1024 * 1024:
            raise ValueError("ticket_too_large")
        result = transfer(json.loads(data.lstrip("\ufeff")), sys.argv[1])
        print(json.dumps(result, ensure_ascii=False), flush=True)
    except Exception as error:
        # 不输出异常正文、请求头、票据或URL。HTTP错误仅保留状态码；具体阶段在stderr。
        code = error.code if isinstance(error, urllib.error.HTTPError) else None
        print(json.dumps({"status": "failed", "errorType": type(error).__name__, "httpStatus": code,
                          "message": "传输未确认完成；先用原uploadId查询回执，文件未收到时再按错误检查出口或续签。"},
                         ensure_ascii=False), flush=True)
        sys.exit(1)
