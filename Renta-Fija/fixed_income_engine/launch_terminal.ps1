# ===============================================================================
# MOTOR CUANTITATIVO DE RENTA FIJA - SMART LAUNCHER & HEALTH GUARANTEE
# Abre el navegador en http://localhost:8503 y garantiza ejecucion 100% en segundo plano
# (Sin consolas, sin CMD, sin terminales abiertas)
# ===============================================================================

$workDir = "C:\Users\david\Desktop\Casa\Inversiones\Renta Fija\fixed_income_engine"
$pyExe = "C:\Users\david\AppData\Local\Programs\Python\Python312\python.exe"

if (-not (Test-Path $pyExe)) {
    $pyCmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($pyCmd) { $pyExe = $pyCmd.Source }
}

Set-Location $workDir

function Test-TerminalAlive {
    try {
        $resp = Invoke-WebRequest -Uri "http://localhost:8503/_stcore/health" -UseBasicParsing -TimeoutSec 1 -ErrorAction Stop
        return ($resp.StatusCode -eq 200)
    } catch {
        return $false
    }
}

# 1. Si el servidor no esta respondiendo, iniciarlo inmediatamente en segundo plano
if (-not (Test-TerminalAlive)) {
    # Matar posibles procesos huerfanos ocupando el puerto 8503 (excluyendo PID 0)
    $conns = Get-NetTCPConnection -LocalPort 8503 -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -gt 0 }
    if ($conns) {
        $conns | ForEach-Object {
            Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue
        }
        Start-Sleep -Milliseconds 400
    }

    # Lanzamiento nativo silencioso de Streamlit sin ventana de consola (array de argumentos estricto)
    $streamlitArgs = @(
        "-u",
        "-m", "streamlit",
        "run", "app.py",
        "--server.address", "0.0.0.0",
        "--server.port", "8503",
        "--server.headless", "true",
        "--browser.gatherUsageStats", "false"
    )
    Start-Process -FilePath $pyExe -ArgumentList $streamlitArgs -WorkingDirectory $workDir -WindowStyle Hidden

    # Esperar confirmacion de que responde HTTP 200 (hasta 15 segundos)
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Milliseconds 500
        if (Test-TerminalAlive) {
            break
        }
    }
}

# 2. Asegurar que el Watchdog permanente este activo en segundo plano
$watchdogRunning = Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -and $_.CommandLine -like "*fixed_income_engine\watchdog.ps1*" }
if (-not $watchdogRunning) {
    $watchdogArgs = @(
        "-NoProfile",
        "-ExecutionPolicy", "Bypass",
        "-WindowStyle", "Hidden",
        "-File", "$workDir\watchdog.ps1"
    )
    Start-Process -FilePath "powershell.exe" -ArgumentList $watchdogArgs -WorkingDirectory $workDir -WindowStyle Hidden
}

# 3. Abrir el navegador directamente en http://localhost:8503
Start-Process "http://localhost:8503"
