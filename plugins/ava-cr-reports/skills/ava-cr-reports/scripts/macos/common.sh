#!/bin/bash
# macOS自带工具实现，不启动Python或Node。由具体脚本加载共享的JSON/HTTP处理。
set -euo pipefail
umask 077
stage=prepare
tempDir=''
cleanup() {
    if [[ -n "$tempDir" && -d "$tempDir" ]]; then
        # 只移除本进程mktemp创建的目录；从不计算或递归清理用户目录。
        /bin/rm -f "$tempDir"/*
        /bin/rmdir "$tempDir"
    fi
}
failed() {
    printf '{"status":"failed","stage":"%s","message":"保留原身份查询状态；检查票据、出口及文件校验。"}\n' "$stage"
    exit 1
}
trap cleanup EXIT
trap failed ERR
if [[ "$(uname -s)" != Darwin ]]; then
    printf '{"status":"unsupported","message":"此实现需要macOS系统工具。"}\n'
    exit 2
fi
for commandPath in /usr/bin/plutil /usr/bin/curl /usr/bin/shasum /usr/bin/osascript; do
    [[ -x "$commandPath" ]] || failed
done
tempDir=$(/usr/bin/mktemp -d "$PWD/.ava-transfer.XXXXXX")

get() {
    /usr/bin/plutil -extract "$2" raw -o - -- "$1" 2>/dev/null
}

config() {
    local url="$1"
    [[ "$url" == https://* && "$url" != *$'\n'* && "$url" != *$'\r'* && "$url" != *'#'* ]] || failed
    local authority="${url#https://}"
    authority="${authority%%/*}"
    [[ "$authority" != *'@'* && -n "$authority" ]] || failed
    # curl配置文件避免把签名URL或Bearer写到进程命令行；引号与反斜杠须转义。
    url="${url//\\/\\\\}"
    url="${url//\"/\\\"}"
    printf 'url = "%s"\n' "$url" > "$tempDir/request.conf"
    printf 'silent\nconnect-timeout = 15\nmax-time = 180\nproto = "=https"\ntlsv1.2\n' >> "$tempDir/request.conf"
}

http() {
    # 不用-L，不关闭TLS；curl按环境变量处理代理。stderr可能含URL，留在私有临时文件。
    /usr/bin/curl --config "$tempDir/request.conf" "$@" 2> "$tempDir/error"
}
