param(
    [string]$WorkspaceRoot = (Get-Location).Path,
    [switch]$IncludeWorktrees
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PyScript = Join-Path $ScriptDir 'discover-git-repo.py'

$pyArgs = @($PyScript, $WorkspaceRoot)
if ($IncludeWorktrees) {
    $pyArgs += '--include-worktrees'
}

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

Write-Error 'Python runtime not found (tried python, py -3, python3).'
exit 1
