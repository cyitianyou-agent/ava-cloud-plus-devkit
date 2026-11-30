#requires -Version 5.1
<# 解析XML返回有限目录；DTD禁用。不递归输出二进制、连接属性或整份模型。 #>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$path,
    [string]$tag,
    [string]$name,
    [ValidateRange(1, 200)][int]$limit = 30,
    [ValidateRange(0, 2147483647)][int]$offset = 0,
    [ValidateRange(1, 4000)][int]$maxChars = 1000,
    [switch]$text
)
$ErrorActionPreference = 'Stop'
if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') {
    @{ status = 'unsupported'; reason = 'powershell_language_mode'; message = 'Use MCP or an available Python XML script in the permitted environment.' } | ConvertTo-Json -Compress
    exit 2
}
$reader = $null
try {
    if ((Get-Item -LiteralPath $path).Length -gt 67108864) {
        throw 'XML_TOO_LARGE'
    }
    $settings = New-Object Xml.XmlReaderSettings
    $settings.DtdProcessing = [Xml.DtdProcessing]::Prohibit
    $settings.XmlResolver = $null
    $settings.MaxCharactersInDocument = 67108864
    $reader = [Xml.XmlReader]::Create([IO.Path]::GetFullPath($path), $settings)
    $document = New-Object Xml.XmlDocument
    $document.XmlResolver = $null
    $document.Load($reader)
    $counts = @{}
    $nodes = New-Object Collections.Generic.List[object]
    $matched = 0
    foreach ($node in $document.SelectNodes('//*')) {
        $local = $node.LocalName
        $counts[$local]++
        $label = $node.GetAttribute('name')
        if (!$label) {
            $label = $node.GetAttribute('Name')
        }
        if (($tag -and $local -cne $tag) -or ($name -and $label -cne $name)) {
            continue
        }
        if ($matched -ge $offset -and $matched -lt $offset + $limit) {
            $attrs = @{}
            foreach ($attr in $node.Attributes) {
                if ($attr.Name.ToLowerInvariant() -in @('id', 'ref', 'name', 'type', 'scope') -or
                    ($local -ceq 'Ref' -and $attr.Name -ceq 'path')) {
                    $attrs[$attr.Name] = $attr.Value
                }
            }
            $item = @{ tag = $local; attributes = $attrs }
            if ($text) {
                $direct = ''
                foreach ($child in $node.ChildNodes) {
                    if ($child.NodeType -in @([Xml.XmlNodeType]::Text, [Xml.XmlNodeType]::CDATA)) {
                        $direct += $child.Value
                    }
                }
                $item.text = $direct.Substring(0, [Math]::Min($direct.Length, $maxChars))
                $item.truncated = $direct.Length -gt $maxChars
            }
            if ($node.HasAttribute('image')) {
                $item.imageEncodedChars = $node.GetAttribute('image').Length
            }
            $nodes.Add($item)
        }
        $matched++
    }
    $next = $null
    if ($offset + $nodes.Count -lt $matched) {
        $next = $offset + $nodes.Count
    }
    @{ status = 'ok'; root = $document.DocumentElement.Name; counts = $counts; matched = $matched; nodes = @($nodes.ToArray()); nextOffset = $next } | ConvertTo-Json -Depth 12 -Compress
}
catch {
    @{ status = 'failed'; message = 'XML读取失败；检查格式、大小或DTD声明。' } | ConvertTo-Json -Compress
    exit 1
}
finally {
    if ($reader) {
        $reader.Dispose()
    }
}
