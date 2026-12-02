param(
    [ValidateSet("fast", "full")]
    [string]$Mode = "fast"
)
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PyScript = Join-Path $ScriptDir "validate.py"

if (Get-Command python -ErrorAction SilentlyContinue) {
    & python $PyScript --mode $Mode
    exit $LASTEXITCODE
}
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 $PyScript --mode $Mode
    exit $LASTEXITCODE
}
if (Get-Command python3 -ErrorAction SilentlyContinue) {
    & python3 $PyScript --mode $Mode
    exit $LASTEXITCODE
}

Write-Error "Python runtime not found (tried python, py -3, python3)."
exit 1
