"""从MCP响应提取唯一传输对象到新临时文件；不在stdout输出凭证。

用法：python transfer_input.py ticket /work/ticket.json < response.json
或：python transfer_input.py download /work/download.json < response.json
仅认识MCP/JSON-RPC及本平台交接包装，不递归猜测任意业务字段。
"""
import argparse
import json
import os
import sys


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8-sig")
    sys.stdout.reconfigure(encoding="ascii")
    parser = argparse.ArgumentParser(description="Save a unique MCP transfer object without printing secrets")
    parser.add_argument("kind", choices=["ticket", "download"])
    parser.add_argument("path")
    parser.add_argument("--input", help="Read UTF-8 response from a file instead of shell stdin")
    args = parser.parse_args()
    created = False
    try:
        if args.input:
            with open(args.input, encoding="utf-8-sig") as source:
                data = source.read(4 * 1024 * 1024 + 1)
        else:
            data = sys.stdin.read(4 * 1024 * 1024 + 1)
        if len(data) > 4 * 1024 * 1024:
            raise ValueError("input_too_large")
        queue = [(json.loads(data), 0)]
        matches = {}
        visited = 0
        while queue:
            value, depth = queue.pop(0)
            visited += 1
            if visited > 64 or depth > 8:
                raise ValueError("wrapper_too_deep")
            if not isinstance(value, dict):
                continue
            if value.get("isError") is True or "error" in value:
                raise ValueError("tool_error")
            # 只输出传输脚本需要的字段，避免把普通说明或另一文件当票据。
            candidate = None
            if args.kind == "ticket" and all(key in value for key in (
                    "uploadId", "uploadUrl", "statusUrl", "uploadToken", "expiresAt", "maxFileBytes")):
                candidate = {key: value[key] for key in (
                    "uploadId", "uploadUrl", "statusUrl", "uploadToken", "expiresAt", "maxFileBytes",
                    "acceptedKind", "receipt") if key in value}
            if args.kind == "download" and isinstance(value.get("url"), str) and isinstance(value.get("file"), dict):
                file = value["file"]
                if "size" in file and "sha256" in file:
                    candidate = {"url": value["url"], "file": {"size": file["size"], "sha256": file["sha256"]}}
            if candidate is not None:
                matches[json.dumps(candidate, sort_keys=True)] = candidate
            for key in ("structuredContent", "result", "handoff", "ticket"):
                if isinstance(value.get(key), dict):
                    queue.append((value[key], depth + 1))
            for block in value.get("content", []) if isinstance(value.get("content"), list) else []:
                if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str):
                    try:
                        parsed = json.loads(block["text"])
                    except ValueError:
                        continue
                    queue.append((parsed, depth + 1))
        if len(matches) != 1:
            raise ValueError("transfer_object_missing_or_ambiguous")
        # O_EXCL拒绝覆盖和跟随已有链接；POSIX下仅当前用户可读写，Windows继承工作目录ACL。
        descriptor = os.open(args.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        created = True
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            json.dump(next(iter(matches.values())), output, ensure_ascii=True)
            output.write("\n")
        print(json.dumps({"status": "ok", "kind": args.kind, "saved": True}))
    except (OSError, ValueError, TypeError) as error:
        if created:
            os.unlink(args.path)
        print(json.dumps({"status": "failed", "errorType": type(error).__name__,
                          "message": "Check response shape and use a new private output path."}))
        sys.exit(1)
