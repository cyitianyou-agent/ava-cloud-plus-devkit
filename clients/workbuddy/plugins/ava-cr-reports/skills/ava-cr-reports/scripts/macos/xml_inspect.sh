#!/bin/bash
# 用法：/bin/bash xml_inspect.sh file.xml [LocalTagName] [limit]
# macOS xmllint仅做有界目录读取；复杂SQL/Model引用优先用MCP证据或可用XML运行时。
source "$(cd "$(dirname "$0")" && pwd)/common.sh"
[[ $# -ge 1 && $# -le 3 && -x /usr/bin/xmllint && -f "$1" ]] || failed
[[ "$(/usr/bin/stat -f '%z' "$1")" -le 67108864 ]] || failed
stage=xml
# 扫描移除NUL的副本，防止UTF-16/32声明绕过检查；绝不启用--noent/--xinclude。
if /usr/bin/tr -d '\000' < "$1" | /usr/bin/grep -Ei '<![[:space:]]*(DOCTYPE|ENTITY)' > /dev/null; then
    failed
fi
query='//*'
if [[ -n "${2:-}" ]]; then
    [[ "$2" =~ ^[A-Za-z_][A-Za-z0-9_.-]*$ ]] || failed
    query="//*[local-name()='$2']"
fi
limit="${3:-30}"
[[ "$limit" =~ ^[0-9]+$ && "$limit" -ge 1 && "$limit" -le 200 ]] || failed
count=$(/usr/bin/xmllint --nonet --xpath "count($query)" "$1" 2> "$tempDir/error")
args=("$count")
for ((i=1; i<=count && i<=limit; i++)); do
    localTag=$(/usr/bin/xmllint --nonet --xpath "local-name(($query)[$i])" "$1" 2> "$tempDir/error")
    name=$(/usr/bin/xmllint --nonet --xpath "string((($query)[$i]/@name | ($query)[$i]/@Name)[1])" "$1" 2> "$tempDir/error")
    args+=("$localTag" "$name")
done
/usr/bin/osascript -l JavaScript -e 'function run(a) { var n=[]; for(var i=1;i<a.length;i+=2)n.push({tag:a[i],attributes:{name:a[i+1]}}); return JSON.stringify({status:"ok",matched:Number(a[0]),nodes:n,truncated:Number(a[0])>n.length}); }' "${args[@]}"
