param([string]$task)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$exe = './blenderlab/.runtime/blender-4.5.5-windows-x64/blender.exe'
$env:TEMP = $PSScriptRoot
$env:TMP = $PSScriptRoot
$env:BLENDER_USER_CONFIG = $PSScriptRoot + '\config'
$env:PYTHONDONTWRITEBYTECODE = '1'
$arguments = @('--background','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','1','--python',"$task.py")
$timer = [System.Diagnostics.Stopwatch]::StartNew()
$code = 1
$log = "$task.log"
try {
  Add-Content -LiteralPath .\commands.log -Encoding UTF8 -Value "$([DateTime]::UtcNow.ToString('o')) .\run.ps1 $task | & '$exe' $($arguments -join ' ') | results in $log"
  & $exe @arguments 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $log
  $code = $LASTEXITCODE
} catch {
  Add-Content -LiteralPath .\commands.log -Encoding UTF8 -Value "exception $_"
  throw
} finally {
  Add-Content -LiteralPath .\commands.log -Encoding UTF8 -Value "exit $code elapsed $($timer.Elapsed.TotalSeconds)s $(if ($code -ne 0) {'FAILED'} else {'OK'})"
}
exit $code
