#requires -Version 5.1
<#
.SYNOPSIS
将Agent已获得授权的本地报表或图片按票据允许的类型直接上传到平台，不需要SDK、管理员或网页登录。
.DESCRIPTION
优先使用cr_prepare_local_upload返回的内联ticket；已有uploadId可用cr_get_upload_ticket续签。把票据JSON通过管道传入本脚本，
不要把uploadToken拼进URL。脚本先查询原请求的回执；已有fileId则直接返回，不重复传输。
.EXAMPLE
$ticketJson | & .\upload.ps1 -path 'C:\reports\生产订单.rpt'
返回fileId后，Agent用原contextId继续cr_analyze_report，无需用户再次确认或复制ID。
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$path,
    [Parameter(ValueFromPipeline)][string]$ticketJson
)
begin {
    $ErrorActionPreference = 'Stop'
    # 在创建.NET对象前明确报告宿主限制；这不是上传失败，也不改变系统执行策略。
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
    $stage = 'ticket'
    try {
        $ticket = $inputText.ToString().TrimStart([char]0xFEFF) | ConvertFrom-Json
        if ($ticket.receipt.fileId -and $ticket.receipt.transfer.fileConfirmed) {
            @{ uploadId = $ticket.uploadId; fileId = $ticket.receipt.fileId; status = 'fileReceived' } | ConvertTo-Json -Compress
            return
        }
        $uploadUrl = [uri]$ticket.uploadUrl
        $statusUrl = [uri]$ticket.statusUrl
        # PowerShell 7会把JSON日期变为DateTime；不可再隐式转为无时区字符串后Parse，
        # 否则UTC时间会被当成本地时间。5.1保留字符串，要求显式时区并按原偏移解析。
        $expires = [DateTimeOffset]::MinValue
        $validExpiry = $false
        if ($ticket.expiresAt -is [DateTimeOffset]) {
            $expires = $ticket.expiresAt
            $validExpiry = $true
        }
        elseif ($ticket.expiresAt -is [DateTime] -and $ticket.expiresAt.Kind -ne [DateTimeKind]::Unspecified) {
            $expires = [DateTimeOffset]::new($ticket.expiresAt)
            $validExpiry = $true
        }
        elseif ($ticket.expiresAt -is [string] -and $ticket.expiresAt -match '(Z|[+-]\d{2}:\d{2})$') {
            $validExpiry = [DateTimeOffset]::TryParse($ticket.expiresAt, [Globalization.CultureInfo]::InvariantCulture,
                [Globalization.DateTimeStyles]::None, [ref]$expires)
        }
        if (!$uploadUrl.IsAbsoluteUri -or $uploadUrl.Scheme -ne 'https' -or $uploadUrl.UserInfo -or
            $uploadUrl.Fragment -or $uploadUrl.Query -or $uploadUrl.AbsoluteUri -ne $statusUrl.AbsoluteUri -or
            $uploadUrl.AbsolutePath -notmatch '/api/v1/client-uploads/[0-9a-f-]{36}$' -or
            $uploadUrl.AbsolutePath -notlike ('*/api/v1/client-uploads/' + [string]$ticket.uploadId) -or
            !$ticket.uploadToken -or !$validExpiry -or $expires -le [DateTimeOffset]::UtcNow) {
            throw '请使用cr_get_upload_ticket返回的有效HTTPS上传票据。'
        }
        Add-Type -AssemblyName System.Net.Http
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        $handler = New-Object Net.Http.HttpClientHandler
        $handler.AllowAutoRedirect = $false
        $handler.UseCookies = $false
        $client = New-Object Net.Http.HttpClient($handler)
        # GET同时验证实际脚本出口和原回执，不把MCP连通视为上传域名可达；只有确认后才发送文件。
        $client.Timeout = [TimeSpan]::FromMinutes(3)
        $client.DefaultRequestHeaders.Authorization = New-Object Net.Http.Headers.AuthenticationHeaderValue('Bearer', $ticket.uploadToken)
        try {
            $stage = 'receipt'
            [Console]::Error.WriteLine('stage: receipt')
            $probe = New-Object Threading.CancellationTokenSource
            $probe.CancelAfter(10000)
            try {
                $response = $client.GetAsync($statusUrl, $probe.Token).GetAwaiter().GetResult()
            }
            finally {
                $probe.Dispose()
            }
            try {
                if (!$response.IsSuccessStatusCode) {
                    throw ('上传状态查询失败，HTTP ' + [int]$response.StatusCode + '；请查询或续签原uploadId，不要另建请求。')
                }
                $saved = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult() | ConvertFrom-Json
            }
            finally {
                $response.Dispose()
            }
            if ($saved.fileId) {
                $saved | ConvertTo-Json -Depth 10 -Compress
                return
            }
            # 只有平台尚未接收文件时才读取本地源文件；已有回执不依赖源文件仍在原路径。
            $file = Get-Item -LiteralPath $path
            $kind = if ($ticket.acceptedKind) { [string]$ticket.acceptedKind } else { 'rpt' }
            $types = if ($kind -in @('jpg', 'jpeg')) { @('.jpg', '.jpeg') } else { @('.' + $kind) }
            if ($file.PSIsContainer -or $file.Extension -notin $types -or $file.Length -le 0 -or
                $file.Length -gt 104857600 -or $file.Length -gt $ticket.maxFileBytes) {
                throw '请选择与原上传请求类型和大小限制相符的本地文件。'
            }
            $form = New-Object Net.Http.MultipartFormDataContent
            try {
                # StreamContent负责关闭文件流，二进制不经过模型或Base64重编码。
                $body = New-Object Net.Http.StreamContent([IO.File]::OpenRead($file.FullName))
                $form.Add($body, 'file', $file.Name)
                $stage = 'upload'
                [Console]::Error.WriteLine('stage: upload')
                $response = $client.PostAsync($uploadUrl, $form).GetAwaiter().GetResult()
                try {
                    if (!$response.IsSuccessStatusCode) {
                        throw ('文件上传失败，HTTP ' + [int]$response.StatusCode + '；保留原contextId/uploadId查询回执后重试。')
                    }
                    $result = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult() | ConvertFrom-Json
                    if (!$result.fileId) {
                        throw '平台尚未确认文件ID，不能声称上传完成。'
                    }
                    $result | ConvertTo-Json -Depth 10 -Compress
                }
                finally {
                    $response.Dispose()
                }
            }
            finally {
                $form.Dispose()
            }
        }
        finally {
            $client.Dispose()
            $handler.Dispose()
        }
    }
    catch {
        # 解析或HTTP异常可能包含敏感JSON/地址，统一返回阶段而不回显异常正文。
        $status = 'failed'
        if ($stage -eq 'upload') {
            $status = 'unknown'
        }
        @{ status = $status; stage = $stage; errorCode = 'UPLOAD_UNCONFIRMED';
            message = '尚未确认上传；先按原uploadId查询回执，再检查出口或续签。' } | ConvertTo-Json -Compress
        exit 1
    }
}
