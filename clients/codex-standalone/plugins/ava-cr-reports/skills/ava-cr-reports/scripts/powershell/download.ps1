#requires -Version 5.1
<# 从管道读cr_download_file的URL响应；按大小和SHA256校验，保留.part续传。 #>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$path,
    [Parameter(ValueFromPipeline)][string]$ticketJson
)
begin {
    # 所需.NET流/哈希在ConstrainedLanguage不可用；先返回可判读状态，不访问网络或文件。
    if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') {
        @{ status = 'unsupported'; reason = 'powershell_language_mode'; message = 'Use an available Python or Node script in the permitted environment.' } | ConvertTo-Json -Compress
        exit 2
    }
    $inputText = New-Object Text.StringBuilder
}
process {
    if ($ticketJson) {
        [void]$inputText.AppendLine($ticketJson)
    }
}
end {
    $ErrorActionPreference = 'Stop'
    function Get-Digest([string]$file) {
        # 直接使用Framework，避免从PowerShell 7启动5.1时模块路径不同而找不到Get-FileHash。
        $sha = [Security.Cryptography.SHA256]::Create()
        $source = [IO.File]::OpenRead($file)
        try {
            return [BitConverter]::ToString($sha.ComputeHash($source)).Replace('-', '').ToLowerInvariant()
        }
        finally {
            $source.Dispose()
            $sha.Dispose()
        }
    }
    $client = $null
    $response = $null
    $request = $null
    $output = $null
    $stream = $null
    $stage = 'ticket'
    try {
        $ticket = $inputText.ToString().TrimStart([char]0xFEFF) | ConvertFrom-Json
        $url = [uri]$ticket.url
        if (!$url.IsAbsoluteUri -or $url.Scheme -ne 'https' -or $url.UserInfo -or $url.Fragment -or
            $null -eq $ticket.file.size -or $ticket.file.size -lt 0 -or $ticket.file.sha256 -cnotmatch '^[0-9a-f]{64}$') {
            throw 'INVALID_METADATA'
        }
        $size = [long]$ticket.file.size
        $expected = $ticket.file.sha256
        $stage = 'localFile'
        $path = [IO.Path]::GetFullPath($path)
        if (Test-Path -LiteralPath $path) {
            $item = Get-Item -LiteralPath $path -Force
            if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $item.PSIsContainer -or
                $item.Length -ne $size -or (Get-Digest $path) -ne $expected) {
                throw 'DESTINATION_EXISTS'
            }
            @{ status = 'ok'; savedToClient = $true; size = $size; sha256 = $expected } | ConvertTo-Json -Compress
            return
        }
        $partial = $path + '.part'
        $start = 0L
        if (Test-Path -LiteralPath $partial) {
            $prior = Get-Item -LiteralPath $partial -Force
            if ($prior.PSIsContainer -or ($prior.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $prior.Length -gt $size) {
                throw 'INVALID_PARTIAL'
            }
            $start = $prior.Length
        }
        if (!(Test-Path -LiteralPath $partial) -or $start -ne $size) {
            $stage = 'httpSetup'
            Add-Type -AssemblyName System.Net.Http
            [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
            $handler = New-Object Net.Http.HttpClientHandler
            $handler.AllowAutoRedirect = $false
            $handler.UseCookies = $false
            $client = New-Object Net.Http.HttpClient($handler)
            $client.Timeout = [TimeSpan]::FromSeconds(120)
            $request = New-Object Net.Http.HttpRequestMessage([Net.Http.HttpMethod]::Get, $url)
            [void]$request.Headers.TryAddWithoutValidation('Accept-Encoding', 'identity')
            if ($start -gt 0) {
                $request.Headers.Range = New-Object Net.Http.Headers.RangeHeaderValue($start, $null)
            }
            [Console]::Error.WriteLine('stage: download')
            $stage = 'httpRequest'
            $response = $client.SendAsync($request, [Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
            if ([int]$response.StatusCode -eq 206) {
                $range = $response.Content.Headers.ContentRange
                if (!$range -or $range.From -ne $start -or $range.Length -ne $size -or $range.To -ne $size - 1) {
                    throw 'INVALID_RANGE'
                }
            }
            elseif ([int]$response.StatusCode -eq 200) {
                $start = 0L
            }
            else {
                throw ('HTTP_' + [int]$response.StatusCode)
            }
            $mode = [IO.FileMode]::Create
            if ($start -gt 0) {
                $mode = [IO.FileMode]::Append
            }
            $output = New-Object IO.FileStream($partial, $mode, [IO.FileAccess]::Write, [IO.FileShare]::None)
            $stage = 'responseBody'
            $stream = $response.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
            $buffer = New-Object byte[] 65536
            $total = $start
            while (($count = $stream.Read($buffer, 0, $buffer.Length)) -gt 0) {
                $total += $count
                if ($total -gt $size) {
                    throw 'SIZE_EXCEEDED'
                }
                $output.Write($buffer, 0, $count)
            }
            $output.Dispose()
            $output = $null
        }
        $stage = 'verification'
        if ((Get-Item -LiteralPath $partial).Length -ne $size -or
            (Get-Digest $partial) -ne $expected) {
            throw 'VERIFICATION_FAILED'
        }
        $stage = 'finalize'
        [IO.File]::Move($partial, $path)
        @{ status = 'ok'; savedToClient = $true; size = $size; sha256 = $expected } | ConvertTo-Json -Compress
    }
    catch {
        # 底层异常可能含URL，不输出原Message。自定义阶段码可直接安全公开。
        $code = 'DOWNLOAD_FAILED'
        if ($_.Exception.Message -cmatch '^[A-Z][A-Z_0-9]+$') {
            $code = $_.Exception.Message
        }
        # 仅记录有界异常类型/数值，定位受限宿主、TLS和文件步骤；原Message/URL/请求头均不输出。
        $causes = @()
        $cause = $_.Exception
        while ($null -ne $cause -and $causes.Count -lt 4) {
            $nativeCode = $null
            if ($cause -is [ComponentModel.Win32Exception]) {
                $nativeCode = $cause.NativeErrorCode
                # Schannel在部分受限宿主中拿不到TLS凭证。不是平台401，也不是证书应被忽略。
                if ($nativeCode -eq -2146893042) {
                    $code = 'TLS_HOST_CREDENTIALS_UNAVAILABLE'
                }
            }
            $causes += @{ type = $cause.GetType().FullName; hresult = $cause.HResult; nativeCode = $nativeCode }
            $cause = $cause.InnerException
        }
        @{ status = 'failed'; savedToClient = $false; errorCode = $code; stage = $stage; causes = $causes;
            message = 'Keep the original fileId; check the reported stage, network and expiry. Preserve .part for recovery.' } | ConvertTo-Json -Depth 5 -Compress
        exit 1
    }
    finally {
        foreach ($resource in @($stream, $output, $response, $request, $client)) {
            if ($null -ne $resource) {
                $resource.Dispose()
            }
        }
    }
}
