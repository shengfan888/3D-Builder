$timer = [System.Diagnostics.Stopwatch]::StartNew()
$ErrorActionPreference = 'Stop'
try {
 $data = [System.IO.File]::ReadAllBytes((Join-Path $PSScriptRoot 'result.glb'))
 $glbJson = [System.Text.Encoding]::UTF8.GetString($data,20,[System.BitConverter]::ToUInt32($data,12))
 $glbJson | Set-Content -LiteralPath .\glb.json -Encoding UTF8
 $glbJson
 Add-Content -LiteralPath .\commands.log -Encoding UTF8 -Value "$([DateTime]::UtcNow.ToString('o')) .\glb_header.ps1 | elapsed $($timer.Elapsed.TotalSeconds)s | success, results glb.json"
} catch {
 Add-Content -LiteralPath .\commands.log -Encoding UTF8 -Value "FAILED .\glb_header.ps1 $($timer.Elapsed.TotalSeconds)s $_"
 throw
}
