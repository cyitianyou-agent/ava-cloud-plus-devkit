#!/bin/bash
# 用法：/bin/bash download.sh /output/report.rpt < download.json
source "$(cd "$(dirname "$0")" && pwd)/common.sh"
[[ $# -eq 1 ]] || failed
/bin/cat > "$tempDir/ticket.json"
/usr/bin/plutil -lint -- "$tempDir/ticket.json" >/dev/null
url=$(get "$tempDir/ticket.json" url)
size=$(get "$tempDir/ticket.json" file.size)
sha=$(get "$tempDir/ticket.json" file.sha256)
[[ "$size" =~ ^[0-9]+$ && "$sha" =~ ^[0-9a-f]{64}$ ]] || failed
file="$1"
partial="$file.part"
stage=destination
[[ ! -L "$file" && ! -L "$partial" ]] || failed
if [[ -e "$file" ]]; then
    [[ -f "$file" && "$(/usr/bin/stat -f '%z' "$file")" -eq "$size" ]] || failed
    actual=$(/usr/bin/shasum -a 256 "$file")
    [[ "${actual%% *}" == "$sha" ]] || failed
    printf '{"status":"ok","savedToClient":true,"size":%s,"sha256":"%s"}\n' "$size" "$sha"
    exit 0
fi
start=0
if [[ -e "$partial" ]]; then
    [[ -f "$partial" ]] || failed
    start=$(/usr/bin/stat -f '%z' "$partial")
fi
[[ "$start" -le "$size" ]] || failed
if [[ ! -e "$partial" || "$start" -ne "$size" ]]; then
    config "$url"
    printf 'header = "Accept-Encoding: identity"\n' >> "$tempDir/request.conf"
    if [[ "$start" -gt 0 ]]; then
        printf 'header = "Range: bytes=%s-"\n' "$start" >> "$tempDir/request.conf"
    fi
    stage=download
    printf 'stage: download\n' >&2
    code=$(http --max-filesize "$size" --dump-header "$tempDir/headers" --output "$tempDir/chunk" --write-out '%{http_code}')
    if [[ "$code" == 206 ]]; then
        range=$(/usr/bin/tr -d '\r' < "$tempDir/headers" | /usr/bin/awk 'tolower($1)=="content-range:" {$1=""; sub(/^ /, ""); value=$0} END {print value}')
        [[ "$range" == "bytes $start-$((size - 1))/$size" ]] || failed
        chunkSize=$(/usr/bin/stat -f '%z' "$tempDir/chunk")
        [[ "$chunkSize" -eq $((size - start)) ]] || failed
        /bin/cat "$tempDir/chunk" >> "$partial"
    elif [[ "$code" == 200 ]]; then
        /bin/mv "$tempDir/chunk" "$partial"
    else
        failed
    fi
fi
stage=verify
[[ "$(/usr/bin/stat -f '%z' "$partial")" -eq "$size" ]] || failed
actual=$(/usr/bin/shasum -a 256 "$partial")
[[ "${actual%% *}" == "$sha" ]] || failed
/bin/mv -n "$partial" "$file"
[[ ! -e "$partial" ]] || failed
printf '{"status":"ok","savedToClient":true,"size":%s,"sha256":"%s"}\n' "$size" "$sha"
