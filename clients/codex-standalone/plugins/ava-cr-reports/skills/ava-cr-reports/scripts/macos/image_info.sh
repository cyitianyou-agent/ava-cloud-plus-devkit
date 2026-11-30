#!/bin/bash
# macOS sips读取尺寸，不修改原图；哈希用于素材身份核对。
source "$(cd "$(dirname "$0")" && pwd)/common.sh"
[[ $# -eq 1 && -f "$1" && -x /usr/bin/sips ]] || failed
stage=image
size=$(/usr/bin/stat -f '%z' "$1")
[[ "$size" -le 67108864 ]] || failed
info=$(/usr/bin/sips -g pixelWidth -g pixelHeight "$1" 2> "$tempDir/error")
width=$(printf '%s\n' "$info" | /usr/bin/awk '/pixelWidth:/ {print $2}')
height=$(printf '%s\n' "$info" | /usr/bin/awk '/pixelHeight:/ {print $2}')
[[ "$width" =~ ^[0-9]+$ && "$height" =~ ^[0-9]+$ && "$width" -gt 0 && "$height" -gt 0 ]] || failed
sha=$(/usr/bin/shasum -a 256 "$1")
printf '{"status":"ok","width":%s,"height":%s,"size":%s,"sha256":"%s"}\n' "$width" "$height" "$size" "${sha%% *}"
