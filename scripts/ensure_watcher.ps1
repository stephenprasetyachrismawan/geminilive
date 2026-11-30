# Ensure a single geminilive Google Docs watcher is running and exits when Antigravity closes.
$ErrorActionPreference = "SilentlyContinue"
$RepoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$PidFile = Join-Path $RepoRoot ".geminilive_watcher.pid"
$LogFile = Join-Path $RepoRoot ".geminilive_watcher.log"
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    exit 0
}

if (Test-Path $PidFile) {
    $ExistingPid = (Get-Content $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($ExistingPid -match '^\d+$') {
        $Proc = Get-Process -Id ([int]$ExistingPid) -ErrorAction SilentlyContinue
        if ($Proc -and -not $Proc.HasExited) {
            exit 0
        }
    }
}

$Proc = Start-Process -FilePath $PythonExe `
    -ArgumentList "-m", "geminilive.main", "--watch-process", "Antigravity.exe" `
    -WorkingDirectory $RepoRoot `
    -WindowStyle Hidden `
    -RedirectStandardError $LogFile `
    -PassThru

if ($Proc) {
    Set-Content -Path $PidFile -Value $Proc.Id -Encoding ascii
}
exit 0
