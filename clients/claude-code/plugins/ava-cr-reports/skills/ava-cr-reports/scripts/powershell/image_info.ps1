#requires -Version 5.1
<# Windows System.Drawing读取尺寸；不重编码、不更改原图。 #>
param([Parameter(Mandatory)][string]$path)
$ErrorActionPreference = 'Stop'
if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') {
    @{ status = 'unsupported'; reason = 'powershell_language_mode'; message = 'Use an available Python or Node image script in the permitted environment.' } | ConvertTo-Json -Compress
    exit 2
}
$image = $null
$source = $null
$sha = $null
try {
    if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
        @{ status = 'unsupported'; message = '本脚本使用Windows System.Drawing；其他系统使用对应图片脚本。' } | ConvertTo-Json -Compress
        exit 2
    }
    Add-Type -AssemblyName System.Drawing
    $item = Get-Item -LiteralPath $path
    if ($item.Length -gt 67108864) {
        throw 'IMAGE_TOO_LARGE'
    }
    $image = [Drawing.Image]::FromFile($item.FullName)
    $sha = [Security.Cryptography.SHA256]::Create()
    $source = [IO.File]::OpenRead($item.FullName)
    $digest = [BitConverter]::ToString($sha.ComputeHash($source)).Replace('-', '').ToLowerInvariant()
    @{ status = 'ok'; width = $image.Width; height = $image.Height; size = $item.Length;
        sha256 = $digest } | ConvertTo-Json -Compress
}
catch {
    @{ status = 'failed'; message = '无法读取图片尺寸。' } | ConvertTo-Json -Compress
    exit 1
}
finally {
    if ($source) {
        $source.Dispose()
    }
    if ($sha) {
        $sha.Dispose()
    }
    if ($image) {
        $image.Dispose()
    }
}
