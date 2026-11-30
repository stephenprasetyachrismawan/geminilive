# Start the direct Google Docs <-> Antigravity CLI bridge
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"

& $PythonExe -m geminilive.main @args
