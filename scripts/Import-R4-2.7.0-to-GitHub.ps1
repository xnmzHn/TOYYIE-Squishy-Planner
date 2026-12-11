[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$PluginZip,

    [string]$RepositoryPath = ''
)

$ErrorActionPreference = 'Stop'
$RepositoryUrl = 'https://github.com/xnmzHn/TOYYIE-Squishy-Planner.git'
$BranchName = 'r4-customer-evidence-2.7.0'
$PluginFolderName = 'toyyie-squishy-planner-next'

function Invoke-Git {
    param([Parameter(Mandatory = $true)][string[]]$GitArgs)
    & git @GitArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Git command failed (exit $LASTEXITCODE): git $($GitArgs -join ' ')"
    }
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw 'Git for Windows is required. Install Git, then rerun this script.'
}

$ZipFullPath = (Resolve-Path -LiteralPath $PluginZip).Path
if ([string]::IsNullOrWhiteSpace($RepositoryPath)) {
    $ScriptDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
    $PossibleRepo = Split-Path -Parent $ScriptDirectory
    if (Test-Path -LiteralPath (Join-Path $PossibleRepo '.git')) {
        $RepositoryPath = $PossibleRepo
    } else {
        $RepositoryPath = Join-Path $HOME 'source\TOYYIE-Squishy-Planner'
    }
}
$RepositoryPath = [System.IO.Path]::GetFullPath($RepositoryPath)

if (-not (Test-Path -LiteralPath $RepositoryPath)) {
    $Parent = Split-Path -Parent $RepositoryPath
    if (-not (Test-Path -LiteralPath $Parent)) {
        New-Item -ItemType Directory -Path $Parent -Force | Out-Null
    }
    Invoke-Git -GitArgs @('clone', '--branch', $BranchName, '--single-branch', $RepositoryUrl, $RepositoryPath)
} else {
    if (-not (Test-Path -LiteralPath (Join-Path $RepositoryPath '.git'))) {
        throw "RepositoryPath exists but is not a Git repository: $RepositoryPath"
    }
    $BeforeStatus = (& git -C $RepositoryPath status --porcelain)
    if ($LASTEXITCODE -ne 0) { throw 'Unable to read the local Git status.' }
    if ($BeforeStatus) {
        throw 'The local repository has uncommitted changes. Commit or stash them before importing the 2.7.0 source.'
    }
    Invoke-Git -GitArgs @('-C', $RepositoryPath, 'fetch', 'origin', $BranchName)
    $LocalBranch = (& git -C $RepositoryPath branch --list $BranchName)
    if ($LASTEXITCODE -ne 0) { throw 'Unable to inspect local branches.' }
    if ($LocalBranch) {
        Invoke-Git -GitArgs @('-C', $RepositoryPath, 'checkout', $BranchName)
    } else {
        Invoke-Git -GitArgs @('-C', $RepositoryPath, 'checkout', '-b', $BranchName, "origin/$BranchName")
    }
    Invoke-Git -GitArgs @('-C', $RepositoryPath, 'pull', '--ff-only', 'origin', $BranchName)
}

$CurrentBranch = (& git -C $RepositoryPath branch --show-current).Trim()
if ($LASTEXITCODE -ne 0 -or $CurrentBranch -ne $BranchName) {
    throw "Safety stop: expected branch '$BranchName', found '$CurrentBranch'. No source files were copied."
}

$TargetPluginFolder = Join-Path $RepositoryPath $PluginFolderName
if (Test-Path -LiteralPath $TargetPluginFolder) {
    throw "Safety stop: '$TargetPluginFolder' already exists. Review the branch before replacing any source."
}

$TempDirectory = Join-Path $env:TEMP ('toyyie-sqpn-270-' + [guid]::NewGuid().ToString('N'))
try {
    New-Item -ItemType Directory -Path $TempDirectory -Force | Out-Null
    Expand-Archive -LiteralPath $ZipFullPath -DestinationPath $TempDirectory -Force
    $SourcePluginFolder = Join-Path $TempDirectory $PluginFolderName
    if (-not (Test-Path -LiteralPath (Join-Path $SourcePluginFolder 'toyyie-squishy-planner-next.php'))) {
        throw 'The ZIP does not contain the expected complete WordPress plugin folder.'
    }

    Copy-Item -LiteralPath $SourcePluginFolder -Destination $TargetPluginFolder -Recurse
    Invoke-Git -GitArgs @('-C', $RepositoryPath, 'add', '--', $PluginFolderName)
    $StagedFiles = (& git -C $RepositoryPath diff --cached --name-only)
    if ($LASTEXITCODE -ne 0) { throw 'Unable to inspect staged source files.' }
    if (-not $StagedFiles) { throw 'No plugin files were staged; nothing was committed.' }

    Invoke-Git -GitArgs @('-C', $RepositoryPath, 'commit', '-m', 'Import TOYYIE Squishy Planner 2.7.0 R4 Customer Evidence source')
    Invoke-Git -GitArgs @('-C', $RepositoryPath, 'push', 'origin', $BranchName)
    $CommitSha = (& git -C $RepositoryPath rev-parse HEAD).Trim()
    Write-Host ''
    Write-Host 'R4 source import completed.' -ForegroundColor Green
    Write-Host "Branch: $BranchName"
    Write-Host "Commit: $CommitSha"
    Write-Host "Files staged: $($StagedFiles.Count)"
    Write-Host 'The main branch was not changed.'
} finally {
    if (Test-Path -LiteralPath $TempDirectory) {
        Remove-Item -LiteralPath $TempDirectory -Recurse -Force
    }
}
