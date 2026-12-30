# Start this checkout without stopping other projects or changing database records.
$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$backendPath = Join-Path $projectRoot 'backend'
$frontendPath = Join-Path $projectRoot 'frontend'
$pythonPath = Join-Path $backendPath '.venv\Scripts\python.exe'
$logPath = Join-Path $projectRoot '.qa'
New-Item -ItemType Directory -Force -Path $logPath | Out-Null
function Read-Setting($file, $key, $fallback) {
    $line = Get-Content -LiteralPath $file -ErrorAction SilentlyContinue |
        Where-Object { $_ -match ('^' + [regex]::Escape($key) + '=') } | Select-Object -Last 1
    if ($line) { return $line.Split('=', 2)[1].Trim().Trim('"').Trim("'") }
    return $fallback
}
function Port-Open([int]$port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.Connect('127.0.0.1', $port); return $true }
    catch { return $false }
    finally { $client.Dispose() }
}
function Wait-Http($url) {
    for ($attempt = 0; $attempt -lt 12; $attempt++) {
        try {
            $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5
            if ($response.StatusCode -eq 200) { return }
        } catch { }
        Start-Sleep -Seconds 2
    }
    throw "Service did not become ready: $url. See logs in $logPath."
}
$backendPort = [int](Read-Setting (Join-Path $backendPath '.env') 'RUNSERVER_PORT' '8000')
$frontendPort = [int](Read-Setting (Join-Path $frontendPath '.env.local') 'VITE_PORT' '5173')
$env:DEBUG = 'True'
$env:VITE_API_PROXY_TARGET = "http://127.0.0.1:$backendPort"
$env:VITE_PORT = "$frontendPort"
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Backend virtual environment is missing.' }
if (-not (Port-Open $backendPort)) {
    Start-Process -FilePath $pythonPath -ArgumentList 'manage.py','runserver',"127.0.0.1:$backendPort" `
        -WorkingDirectory $backendPath -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logPath 'local-backend.stdout.log') `
        -RedirectStandardError (Join-Path $logPath 'local-backend.stderr.log')
}
Wait-Http "http://127.0.0.1:$backendPort/api/health/"
if (-not (Port-Open $frontendPort)) {
    Start-Process -FilePath 'cmd.exe' -ArgumentList '/c','npm run dev -- --host 127.0.0.1' `
        -WorkingDirectory $frontendPath -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logPath 'local-frontend.stdout.log') `
        -RedirectStandardError (Join-Path $logPath 'local-frontend.stderr.log')
}
Wait-Http "http://127.0.0.1:$frontendPort/api/health/"
# Synchronous development tasks need no additional database-consuming worker.
$qSync = Read-Setting (Join-Path $backendPath '.env') 'Q_SYNC' 'True'
if ($qSync -match '^(False|0|no)$') { & (Join-Path $projectRoot 'scripts\start-notification-worker.ps1') }
Write-Host "Website: http://127.0.0.1:$frontendPort/ar"
Write-Host "Admin:   http://127.0.0.1:$backendPort/admin/"
Write-Host 'Existing listeners were reused. No migrations or data edits were performed.'
