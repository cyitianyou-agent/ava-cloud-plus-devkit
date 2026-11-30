#!/bin/bash
# 用法：/bin/bash upload.sh /path/report.rpt < ticket.json
source "$(cd "$(dirname "$0")" && pwd)/common.sh"
[[ $# -eq 1 ]] || failed
/bin/cat > "$tempDir/ticket.json"
/usr/bin/plutil -lint -- "$tempDir/ticket.json" >/dev/null
received=$(get "$tempDir/ticket.json" receipt.fileId || true)
confirmed=$(get "$tempDir/ticket.json" receipt.transfer.fileConfirmed || true)
if [[ -n "$received" && "$confirmed" == true ]]; then
    [[ "$received" =~ ^[0-9a-fA-F-]{36}$ ]] || failed
    printf '{"status":"fileReceived","fileId":"%s"}\n' "$received"
    exit 0
fi
url=$(get "$tempDir/ticket.json" uploadUrl)
statusUrl=$(get "$tempDir/ticket.json" statusUrl)
uploadId=$(get "$tempDir/ticket.json" uploadId)
token=$(get "$tempDir/ticket.json" uploadToken)
expires=$(get "$tempDir/ticket.json" expiresAt)
[[ "$uploadId" =~ ^[0-9a-fA-F-]{36}$ && "$url" == "$statusUrl" && "$url" == */api/v1/client-uploads/"$uploadId" ]] || failed
[[ "$url" != *'?'* && "$token" =~ ^[A-Za-z0-9._~+/=-]+$ ]] || failed
expiry=$(/usr/bin/osascript -l JavaScript -e 'function run(a) { return String(Date.parse(a[0]) > Date.now()); }' "$expires")
[[ "$expiry" == true ]] || failed
config "$url"
printf 'header = "Authorization: Bearer %s"\n' "$token" >> "$tempDir/request.conf"
stage=receipt
printf 'stage: receipt\n' >&2
code=$(http --max-filesize 1048576 --output "$tempDir/receipt.json" --write-out '%{http_code}')
[[ "$code" == 200 ]] || failed
received=$(get "$tempDir/receipt.json" fileId || true)
if [[ -n "$received" ]]; then
    /bin/cat "$tempDir/receipt.json"
    exit 0
fi
file="$1"
[[ -f "$file" ]] || failed
file="$(cd "$(dirname "$file")" && pwd)/$(basename "$file")"
kind=$(get "$tempDir/ticket.json" acceptedKind)
ext=$(printf '%s' "${file##*.}" | /usr/bin/tr '[:upper:]' '[:lower:]')
[[ "$ext" == "$kind" || ( "$ext" =~ ^jpe?g$ && "$kind" =~ ^jpe?g$ ) ]] || failed
max=$(get "$tempDir/ticket.json" maxFileBytes)
size=$(/usr/bin/stat -f '%z' "$file")
[[ "$max" =~ ^[0-9]+$ && "$size" -gt 0 && "$size" -le "$max" ]] || failed
file="${file//\\/\\\\}"
file="${file//\"/\\\"}"
stage=upload
printf 'stage: upload\n' >&2
code=$(http --max-filesize 1048576 --form "file=@\"$file\";filename=upload.$ext" --output "$tempDir/receipt.json" --write-out '%{http_code}')
[[ "$code" == 200 ]] || failed
received=$(get "$tempDir/receipt.json" fileId || true)
[[ -n "$received" ]] || failed
/bin/cat "$tempDir/receipt.json"
