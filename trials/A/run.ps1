param([string]$Stage)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$exe=Join-Path $PSScriptRoot '../../blenderlab/.runtime/blender-4.5.5-windows-x64/blender.exe'
$env:TEMP=$PSScriptRoot
$env:TMP=$PSScriptRoot
$env:PYTHONDONTWRITEBYTECODE='1'
$env:BLENDER_USER_RESOURCES=Join-Path $PSScriptRoot "resources"
$arguments=@('--background','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','1','--python',"$Stage.py")
$log="$Stage.log"
if(Test-Path -LiteralPath $log){throw 'This stage has already run.'}
$timer=[System.Diagnostics.Stopwatch]::StartNew()
"Started $(Get-Date -Format o) | $exe $arguments" | Set-Content -LiteralPath $log -Encoding utf8
& $exe @arguments 2>&1 | ForEach-Object { "$_" | Add-Content -LiteralPath $log -Encoding utf8 ; "$_" }
$code=$LASTEXITCODE
$timer.Stop()
"Ended $(Get-Date -Format o) | Exit $code | $($timer.Elapsed.TotalSeconds) seconds" | Add-Content -LiteralPath $log -Encoding utf8
Get-Content -LiteralPath $log -Tail 1
exit $code
