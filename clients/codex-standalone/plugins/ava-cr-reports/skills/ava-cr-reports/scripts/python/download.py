"""从stdin读取MCP的URL下载响应；流式保存并核对file.size/file.sha256。

用法：python download.py /output/report.rpt < download.json
保留.part用于续传；不覆盖已存在且不匹配的最终文件，不输出签名URL。
"""
import hashlib
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, target):
        raise ValueError("redirect")


def digest(path):
    result = hashlib.sha256()
    with open(path, "rb") as source:
        for block in iter(lambda: source.read(65536), b""):
            result.update(block)
    return result.hexdigest()


def download(ticket, path):
    target = urllib.parse.urlsplit(ticket["url"])
    if target.scheme != "https" or target.username or target.password or target.fragment:
        raise ValueError("https_required")
    size = ticket["file"]["size"]
    expected = ticket["file"]["sha256"]
    if type(size) is not int or size < 0 or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("invalid_metadata")
    path = os.path.abspath(path)
    if os.path.lexists(path):
        if not os.path.islink(path) and os.path.getsize(path) == size and digest(path) == expected:
            return {"status": "ok", "savedToClient": True, "size": size, "sha256": expected}
        raise ValueError("destination_exists")
    partial = path + ".part"
    if os.path.islink(partial):
        raise ValueError("partial_is_link")
    start = os.path.getsize(partial) if os.path.exists(partial) else 0
    if start > size:
        raise ValueError("partial_too_large")
    if start != size or not os.path.exists(partial):
        context = ssl.create_default_context()
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=context))
        headers = {"Accept-Encoding": "identity"}
        if start:
            headers["Range"] = "bytes=" + str(start) + "-"
        request = urllib.request.Request(ticket["url"], headers=headers)
        print("stage: download", file=sys.stderr)
        with opener.open(request, timeout=120) as response:
            if response.status == 206:
                value = response.headers.get("Content-Range", "")
                match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", value)
                if not match or int(match[1]) != start or int(match[3]) != size or int(match[2]) != size - 1:
                    raise ValueError("invalid_range")
            elif response.status == 200:
                start = 0
            else:
                raise ValueError("unexpected_http")
            # 响应必须在已知大小内，避免错误HTML或异常服务器无限写磁盘。
            with open(partial, "ab" if start else "wb") as output:
                total = start
                for block in iter(lambda: response.read(65536), b""):
                    total += len(block)
                    if total > size:
                        raise ValueError("size_exceeded")
                    output.write(block)
    if os.path.getsize(partial) != size or digest(partial) != expected:
        raise ValueError("verification_failed")
    os.rename(partial, path)
    return {"status": "ok", "savedToClient": True, "size": size, "sha256": expected}


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8-sig")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        if len(sys.argv) == 2:
            data = sys.stdin.read(1024 * 1024 + 1)
        elif len(sys.argv) == 4 and sys.argv[2] == "--ticket-file":
            with open(sys.argv[3], encoding="utf-8-sig") as source:
                data = source.read(1024 * 1024 + 1)
        else:
            raise ValueError("expected_path_and_optional_ticket_file")
        if len(data) > 1024 * 1024:
            raise ValueError("ticket_too_large")
        print(json.dumps(download(json.loads(data.lstrip("\ufeff")), sys.argv[1])))
    except Exception as error:
        print(json.dumps({"status": "failed", "savedToClient": False, "errorType": type(error).__name__,
                          "httpStatus": error.code if isinstance(error, urllib.error.HTTPError) else None,
                          "message": "下载未确认；检查目标文件及.part，按原fileId重取入口。校验失败时先移走不匹配.part再重试。"}))
        sys.exit(1)
