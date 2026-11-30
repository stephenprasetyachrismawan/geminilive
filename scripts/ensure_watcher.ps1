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
        if ($Proc -and -not $Proc.HasExited -and $Proc.ProcessName -match '^python') {
            exit 0
        }
    }
}

$CmdLine = "`"$PythonExe`" -m geminilive.main --watch-process Antigravity.exe --log-file `"$LogFile`""
$Startup = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = [uint16]0 }
$Result = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine = $CmdLine
    CurrentDirectory = $RepoRoot
    ProcessStartupInformation = $Startup
}

if ($Result -and $Result.ReturnValue -eq 0 -and $Result.ProcessId) {
    Set-Content -Path $PidFile -Value $Result.ProcessId -Encoding ascii
}
exit 0
