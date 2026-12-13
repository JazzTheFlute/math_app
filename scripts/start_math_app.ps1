$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (Test-Path $VenvPython) {
    $PythonExe = $VenvPython
} else {
    $PythonExe = "python"
}

Write-Host "Checking Python dependencies..." -ForegroundColor Cyan
& $PythonExe -c "import fastapi, uvicorn, numpy, sympy, sqlalchemy" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing math_app dependencies..." -ForegroundColor Yellow
    & $PythonExe -m pip install -e ".[dev]"
}

# Discover LAN and Tailscale IPv4 addresses for Android access.
$LanIps = @()
try {
    $LanIps = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object {
            $_.IPAddress -notlike "127.*" -and
            $_.IPAddress -notlike "169.254.*" -and
            $_.AddressState -eq "Preferred"
        } |
        Select-Object -ExpandProperty IPAddress
} catch {}

$TailscaleIp = $null
if (Get-Command tailscale -ErrorAction SilentlyContinue) {
    try {
        $tsOut = (& tailscale ip -4 2>$null | Select-Object -First 1)
        if ($tsOut) { $TailscaleIp = $tsOut.Trim() }
    } catch {}
}

Write-Host ""
Write-Host "=================================================" -ForegroundColor Green
Write-Host " Math App Server Starting on Port 8000" -ForegroundColor Green
Write-Host "=================================================" -ForegroundColor Green
Write-Host " Desktop Browser : http://127.0.0.1:8000"
foreach ($ip in $LanIps) {
    if ($ip -ne $TailscaleIp) {
        Write-Host " Android (Wi-Fi) : http://$ip`:8000"
    }
}
if ($TailscaleIp) {
    Write-Host " Android (Tailscale): http://$TailscaleIp`:8000" -ForegroundColor Cyan
}
Write-Host " Press Ctrl+C to stop the server."
Write-Host "=================================================" -ForegroundColor Green
Write-Host ""

# Open browser once /health responds.
Start-Job -ScriptBlock {
    for ($i = 0; $i -lt 30; $i++) {
        try {
            $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -UseBasicParsing -TimeoutSec 1
            if ($r.StatusCode -eq 200) {
                Start-Process "http://127.0.0.1:8000"
                break
            }
        } catch {}
        Start-Sleep -Milliseconds 300
    }
} | Out-Null

& $PythonExe -m uvicorn math_app.main:app --host 0.0.0.0 --port 8000
