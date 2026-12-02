<#
.SYNOPSIS
    Install the Conventional Commits commit-msg hook into one or more Git repositories.

.PARAMETER Targets
    Optional Git repository root paths. Defaults to the hosting repository when omitted.

.PARAMETER WorkspaceRoot
    Optional workspace directory to scan for Git repositories dynamically.

.PARAMETER IncludeWorktrees
    Also install into Git worktrees (`.git` file).

.PARAMETER ForceUpdate
    Refresh the hook even if already installed.
#>
[CmdletBinding()]
param(
    [string[]]$Targets,
    [string]$WorkspaceRoot,
    [switch]$IncludeWorktrees,
    [switch]$ForceUpdate
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PyScript = Join-Path $ScriptDir "install-commit-msg-hook.py"

$pyArgs = @($PyScript)
if ($Targets) {
    foreach ($t in $Targets) {
        $pyArgs += @("--target", $t)
    }
}
if ($WorkspaceRoot) {
    $pyArgs += @("--workspace-root", $WorkspaceRoot)
}
if ($IncludeWorktrees) {
    $pyArgs += "--include-worktrees"
}
if ($ForceUpdate) {
    $pyArgs += "--force-update"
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

Write-Error "Python runtime not found (tried python, py -3, python3)."
exit 1
