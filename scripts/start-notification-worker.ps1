# Keep one durable Django-Q worker for this checkout, including local previews.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$backendPath = Join-Path $projectRoot 'backend'
$pythonPath = Join-Path $backendPath '.venv\Scripts\python.exe'
$managePath = Join-Path $backendPath 'manage.py'
$worker = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.CommandLine -and $_.CommandLine.Contains($managePath) -and $_.CommandLine -match '\bqcluster\b' } |
    Select-Object -First 1
if (-not $worker) {
    $logPath = Join-Path $projectRoot '.qa'
    New-Item -ItemType Directory -Path $logPath -Force | Out-Null
    $worker = Start-Process -FilePath $pythonPath -ArgumentList "`"$managePath`"", 'qcluster' `
        -WorkingDirectory $backendPath -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $logPath 'notification-worker.stdout.log') `
        -RedirectStandardError (Join-Path $logPath 'notification-worker.stderr.log')
    Write-Host "Notification worker started (PID $($worker.Id))."
} else {
    Write-Host "Notification worker is already running (PID $($worker.ProcessId))."
}
