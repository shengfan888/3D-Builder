param(
    [string]$SourceDir = ""
)
$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$py = Join-Path $PSScriptRoot ".venv/Scripts/python.exe"
$src = @()
if ($SourceDir) { $src = @("--source",$SourceDir) }
Push-Location $PSScriptRoot
try {
    New-Item -ItemType Directory -Path "logs" -Force | Out-Null
    if (-not (Test-Path -LiteralPath $py)) {
        python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
    }
    & $py -m pip --disable-pip-version-check install --only-binary=:all: -r requirements.txt > logs/install-locked.txt 2>&1
    if ($LASTEXITCODE -ne 0) { throw "dependency resolution failed" }
    & $py -u run.py @src > logs/run-main.txt 2>&1
    if ($LASTEXITCODE -ne 0) { throw "first run failed" }
    & $py -u check.py @src > logs/check-main.txt 2>&1
    if ($LASTEXITCODE -ne 0) { throw "first check failed" }
    & $py -u run.py --out replay @src > logs/run-replay.txt 2>&1
    if ($LASTEXITCODE -ne 0) { throw "replay failed" }
    & $py -u check.py --out replay --compare results @src > logs/check-replay.txt 2>&1
    if ($LASTEXITCODE -ne 0) { throw "repeatability check failed" }
    Get-Content -LiteralPath 'logs/check-replay.txt' | Select-Object -Last 9
} finally {
    Pop-Location
}
