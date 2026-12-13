# Run from a fresh PowerShell process, e.g. pwsh -NoProfile -File .\replay.ps1
$ErrorActionPreference = 'Stop'
$base = $PSScriptRoot
$local = Join-Path $base '.deps'
$target = Join-Path $base ('.replay-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
$null = New-Item -ItemType Directory -Path $target
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONIOENCODING = 'utf-8'
if (-not (Test-Path -LiteralPath $local)) {
    python -m pip install --disable-pip-version-check --no-cache-dir --target $local --only-binary=:all: -r (Join-Path $base 'requirements.txt') 2>&1 | Tee-Object -FilePath (Join-Path $target 'install.log')
    if ($LASTEXITCODE -ne 0) { throw 'pip failed. Review install.log.' }
}
$env:PYTHONPATH = $local
foreach ($file in @('run.py','followup.py','verify.py','requirements.txt')) {
    Copy-Item -LiteralPath (Join-Path $base $file) -Destination (Join-Path $target $file)
}
foreach ($test in @('run','followup','verify')) {
    $arguments = @('-S', (Join-Path $target ($test + '.py')))
    if ($test -eq 'verify') { $arguments += $base }
    python @arguments 2>&1 | Tee-Object -FilePath (Join-Path $target ($test + '.log')) | Select-Object -Last 4
    if ($LASTEXITCODE -ne 0) { throw "$test failed in $target. Review log." }
}
Write-Output "Verified replay at $target"
