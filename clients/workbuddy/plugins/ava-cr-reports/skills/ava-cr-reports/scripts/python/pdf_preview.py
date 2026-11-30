"""使用已有Poppler生成供Agent查看的PNG；渲染成功不代表完成视觉检查。

仅依赖Python标准库，不修改PDF，不覆盖或删除已有输出。命令行参数按系统
Unicode传递，stdout始终为ASCII JSON，适用于中文路径及Windows PowerShell。
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading


class PreviewError(Exception):
    def __init__(self, code, status="failed"):
        self.code = code
        self.status = status


def run_tool(command):
    # 两条管道分别限64KiB，持续消费以避免死锁；不向输出复制工具的异常或正文。
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               env=dict(os.environ, LC_ALL="C", LANG="C"), shell=False)
    chunks = [bytearray(), bytearray()]
    overflow = threading.Event()

    def consume(stream, index):
        while True:
            block = stream.read(4096)
            if not block:
                break
            if len(chunks[index]) + len(block) > 65536:
                overflow.set()
                process.kill()
                break
            chunks[index].extend(block)
        stream.close()

    readers = [threading.Thread(target=consume, args=(process.stdout, 0)),
               threading.Thread(target=consume, args=(process.stderr, 1))]
    for reader in readers:
        reader.start()
    timed_out = False
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        timed_out = True
        process.kill()
        process.wait()
    for reader in readers:
        reader.join()
    if timed_out:
        raise PreviewError("tool_timeout")
    if overflow.is_set():
        raise PreviewError("tool_output_limit")
    if process.returncode != 0:
        raise PreviewError("tool_exit")
    return bytes(chunks[0])


def main():
    stage = "arguments"
    try:
        args = sys.argv[1:]
        if len(args) < 2 or (len(args) - 2) % 2:
            raise PreviewError("invalid_arguments")
        options = {"--pages": "1", "--max-size": "1600", "--pdfinfo": "pdfinfo", "--pdftoppm": "pdftoppm"}
        seen = set()
        for index in range(2, len(args), 2):
            key = args[index]
            if key not in options or key in seen:
                raise PreviewError("invalid_arguments")
            seen.add(key)
            options[key] = args[index + 1]
        if not re.fullmatch(r"[1-9][0-9]{0,4}(,[1-9][0-9]{0,4}){0,5}", options["--pages"]):
            raise PreviewError("invalid_pages")
        pages = [int(item) for item in options["--pages"].split(",")]
        if len(set(pages)) != len(pages):
            raise PreviewError("invalid_pages")
        if not re.fullmatch(r"[0-9]{1,4}", options["--max-size"]):
            raise PreviewError("invalid_size")
        max_size = int(options["--max-size"])
        if not 64 <= max_size <= 2400:
            raise PreviewError("invalid_size")

        stage = "input"
        source = Path(args[0]).resolve(strict=True)
        if not source.is_file() or not 8 <= source.stat().st_size <= 100 * 1024 * 1024:
            raise PreviewError("invalid_pdf_size")
        data = source.read_bytes()
        if not re.match(rb"%PDF-[12]\.[0-9]", data[:8]):
            raise PreviewError("invalid_pdf_signature")
        source_hash = hashlib.sha256(data).hexdigest()
        del data

        stage = "capability"
        info_tool = shutil.which(options["--pdfinfo"])
        render_tool = shutil.which(options["--pdftoppm"])
        if not info_tool or not render_tool:
            raise PreviewError("renderer_unavailable", "unsupported")
        stage = "metadata"
        details = run_tool([info_tool, str(source)]).decode("utf-8", errors="replace")
        match = re.search(r"^Pages:\s+([0-9]+)\s*$", details, re.MULTILINE)
        if not match or not 1 <= int(match.group(1)) <= 10000:
            raise PreviewError("invalid_page_count")
        page_count = int(match.group(1))
        if any(page > page_count for page in pages):
            raise PreviewError("page_out_of_range")

        stage = "output"
        output = Path(args[1]).resolve()
        output.mkdir(parents=True, exist_ok=True)
        # 只向本次随机创建且独占的子目录写入；失败也不递归清理任何目录。
        owned = Path(tempfile.mkdtemp(prefix="pdf-preview-", dir=str(output)))
        images = []
        for page in pages:
            stage = "render"
            prefix = owned / ("page-" + str(page))
            run_tool([render_tool, "-f", str(page), "-l", str(page), "-singlefile", "-png",
                      "-scale-to", str(max_size), str(source), str(prefix)])
            stage = "image"
            target = prefix.with_suffix(".png")
            if not target.is_file() or not 24 <= target.stat().st_size <= 32 * 1024 * 1024:
                raise PreviewError("invalid_image_size")
            png = target.read_bytes()
            if png[:8] != b"\x89PNG\r\n\x1a\n" or png[12:16] != b"IHDR":
                raise PreviewError("invalid_png")
            width, height = struct.unpack(">II", png[16:24])
            if not 1 <= width <= max_size or not 1 <= height <= max_size:
                raise PreviewError("invalid_dimensions")
            images.append({"path": str(target), "page": page, "width": width, "height": height,
                           "size": len(png), "sha256": hashlib.sha256(png).hexdigest()})
        stage = "input"
        if source.stat().st_size > 100 * 1024 * 1024 or hashlib.sha256(source.read_bytes()).hexdigest() != source_hash:
            raise PreviewError("input_changed")
        print(json.dumps({"status": "rendered", "pageCount": page_count, "sourceSha256": source_hash,
                          "visualInspection": False, "images": images}, ensure_ascii=True))
        return 0
    except Exception as error:
        code = error.code if isinstance(error, PreviewError) else "operation_failed"
        status = error.status if isinstance(error, PreviewError) else "failed"
        print(json.dumps({"status": status, "stage": stage, "errorType": "preview", "code": code}))
        return 0 if status == "unsupported" else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
