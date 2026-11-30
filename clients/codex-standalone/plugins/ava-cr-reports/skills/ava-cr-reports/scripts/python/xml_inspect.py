"""安全读取XML目录或按标签/名称取有限节点；不修改原件、不展开外部实体。

--text显式输出选中节点文本；--extract-images DIR仅提取File/@image内真实图片。
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter


def inspect(args):
    if os.path.getsize(args.path) > 64 * 1024 * 1024:
        raise ValueError("xml_too_large")
    with open(args.path, "rb") as source:
        raw = source.read()
    # 去掉NUL后扫描也能识别UTF-16/32声明，拒绝DTD及实体而非依赖默认解析器行为。
    if re.search(br"<!\s*(DOCTYPE|ENTITY)\b", raw.replace(b"\x00", b""), re.I):
        raise ValueError("dtd_or_entity_forbidden")
    root = ET.fromstring(raw)
    counts = Counter()
    found = []
    images = []
    matched = 0
    for node in root.iter():
        tag = node.tag.split("}")[-1]
        counts[tag] += 1
        name = node.get("name", node.get("Name", ""))
        selected = (not args.tag or tag == args.tag) and (not args.name or name == args.name)
        if selected:
            if args.offset <= matched < args.offset + args.limit:
                item = {"tag": tag, "attributes": {k: v for k, v in node.attrib.items()
                        if k.lower() in {"id", "ref", "name", "type", "scope"}}}
                if tag == "Ref" and "path" in node.attrib:
                    item["attributes"]["path"] = node.attrib["path"]
                if args.text:
                    # 不递归拼接整个模型的文本；仅返回当前元素的有界直接文本。
                    item["text"] = (node.text or "")[:args.max_chars]
                    item["truncated"] = len(node.text or "") > args.max_chars
                if "image" in node.attrib:
                    item["imageEncodedChars"] = len(node.attrib["image"])
                found.append(item)
            matched += 1
        if args.extract_images and tag == "File" and "image" in node.attrib:
            data = base64.b64decode(re.sub(r"\s", "", node.attrib["image"]), validate=True)
            ext = "png" if data.startswith(b"\x89PNG\r\n\x1a\n") else "jpg" if data.startswith(b"\xff\xd8") else "bmp" if data.startswith(b"BM") else None
            if not ext:
                raise ValueError("unsupported_embedded_image")
            sha = hashlib.sha256(data).hexdigest()
            os.makedirs(args.extract_images, exist_ok=True)
            target = os.path.join(args.extract_images, sha + "." + ext)
            if not os.path.lexists(target):
                with open(target, "xb") as output:
                    output.write(data)
            elif os.path.islink(target) or hashlib.sha256(open(target, "rb").read()).hexdigest() != sha:
                raise ValueError("image_destination_conflict")
            images.append({"file": sha + "." + ext, "size": len(data), "sha256": sha})
    return {"status": "ok", "root": root.tag, "counts": dict(counts), "matched": matched,
            "nodes": found, "nextOffset": args.offset + len(found) if args.offset + len(found) < matched else None,
            "images": images}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--tag")
    parser.add_argument("--name")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--max-chars", type=int, default=1000)
    parser.add_argument("--text", action="store_true")
    parser.add_argument("--extract-images")
    args = parser.parse_args()
    try:
        if not 1 <= args.limit <= 200 or args.offset < 0 or not 1 <= args.max_chars <= 4000:
            raise ValueError("invalid_bounds")
        print(json.dumps(inspect(args), ensure_ascii=False))
    except Exception as error:
        print(json.dumps({"status": "failed", "errorType": type(error).__name__,
                          "message": "XML读取失败；检查格式、大小及外部实体声明。"}, ensure_ascii=False))
        sys.exit(1)
