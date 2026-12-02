param(
  [switch]$UpdateBaseline,
  [switch]$FailOnLeaks,
  [switch]$ReportOnly,
  [switch]$RequireScanner
)
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PyScript = Join-Path $ScriptDir "scan-secrets.py"

$pyArgs = @($PyScript)
if ($UpdateBaseline) { $pyArgs += "--update-baseline" }
if ($FailOnLeaks)    { $pyArgs += "--fail-on-leaks" }
if ($ReportOnly)     { $pyArgs += "--report-only" }
if ($RequireScanner) { $pyArgs += "--require-scanner" }

if (Get-Command python -ErrorAction SilentlyContinue) {
  & python @pyArgs
  exit $LASTEXITCODE
}
if (Get-Command py -ErrorAction SilentlyContinue) {
  & py -3 @pyArgs
  exit $LASTEXITCODE
}
if (Get-Command python3 -ErrorAction SilentlyContinue) {
  & python3 @pyArgs
  exit $LASTEXITCODE
}

Write-Error "Python runtime not found (tried python, py -3, python3)."
exit 1
