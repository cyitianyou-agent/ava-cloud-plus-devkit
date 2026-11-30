"""分页读取技能UTF-8文本，输出ASCII JSON，供中文终端乱码时使用。

只读取显式指定的文本；不改变终端编码、执行策略或系统配置。
用法：python read_text.py /skill/SKILL.md --offset 0 --limit 100
"""
import argparse
import json
from pathlib import Path
import sys


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="ascii")
    parser = argparse.ArgumentParser(description="Read UTF-8 text as bounded ASCII JSON")
    parser.add_argument("path")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    try:
        if args.offset < 0 or not 1 <= args.limit <= 200:
            raise ValueError("invalid_page")
        # 有界读取避免误把大附件当说明加载；解码失败保持失败，不替换字符掩盖问题。
        with Path(args.path).open("rb") as source:
            data = source.read(4 * 1024 * 1024 + 1)
        if len(data) > 4 * 1024 * 1024:
            raise ValueError("text_too_large")
        lines = data.decode("utf-8-sig").splitlines()
        page = []
        length = 0
        for line in lines[args.offset:args.offset + args.limit]:
            if length + len(line) > 24000:
                if not page:
                    raise ValueError("line_too_long")
                break
            page.append(line)
            length += len(line)
        end = args.offset + len(page)
        print(json.dumps({"status": "ok", "offset": args.offset, "lines": page,
                          "nextOffset": end if end < len(lines) else None}, ensure_ascii=True))
    except (OSError, UnicodeError, ValueError) as error:
        # 错误正文可能包含授权目录或文件内容，只返回类型。
        print(json.dumps({"status": "failed", "errorType": type(error).__name__}))
        sys.exit(1)
