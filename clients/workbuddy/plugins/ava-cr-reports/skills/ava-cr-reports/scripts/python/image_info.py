"""读取PNG/JPEG/BMP尺寸、字节数和SHA256，不解码或改变图片。"""
import hashlib
import json
import struct
import sys


def info(path):
    sha = hashlib.sha256()
    size = 0
    with open(path, "rb") as source:
        for block in iter(lambda: source.read(65536), b""):
            sha.update(block)
            size += len(block)
        source.seek(0)
        head = source.read(32)
        if head.startswith(b"\x89PNG\r\n\x1a\n"):
            width, height = struct.unpack(">II", head[16:24])
            kind = "png"
        elif head.startswith(b"BM"):
            header = struct.unpack("<I", head[14:18])[0]
            if header == 12:
                width, height = struct.unpack("<HH", head[18:22])
            elif header >= 40:
                width, height = struct.unpack("<ii", head[18:26])
                height = abs(height)
            else:
                raise ValueError("unsupported_bmp")
            kind = "bmp"
        elif head.startswith(b"\xff\xd8"):
            source.seek(2)
            width = height = 0
            while source.tell() < size:
                if source.read(1) != b"\xff":
                    raise ValueError("invalid_jpeg")
                marker = source.read(1)
                while marker == b"\xff":
                    marker = source.read(1)
                if not marker or marker[0] in {0xD9, 0xDA}:
                    break
                if marker[0] in {0x01, *range(0xD0, 0xD8)}:
                    continue
                length = struct.unpack(">H", source.read(2))[0]
                if length < 2:
                    raise ValueError("invalid_jpeg_length")
                if marker[0] in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
                    _, height, width = struct.unpack(">BHH", source.read(5))
                    break
                source.seek(length - 2, 1)
            kind = "jpg"
        else:
            raise ValueError("unsupported_format")
    if width <= 0 or height <= 0:
        raise ValueError("invalid_dimensions")
    return {"status": "ok", "kind": kind, "width": width, "height": height, "size": size, "sha256": sha.hexdigest()}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        if len(sys.argv) != 2:
            raise ValueError("expected_path")
        print(json.dumps(info(sys.argv[1])))
    except Exception as error:
        print(json.dumps({"status": "failed", "errorType": type(error).__name__, "message": "无法读取PNG/JPEG/BMP尺寸。"}))
        sys.exit(1)
