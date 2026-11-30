# ===============================================================================
# MOTOR CUANTITATIVO DE RENTA FIJA - HIGH-AVAILABILITY WATCHDOG DAEMON
# Mantiene Streamlit permanentemente activo en el puerto 8503 sin intervencion
# ===============================================================================

$workDir = "C:\Users\david\Desktop\Casa\Inversiones\Renta Fija\fixed_income_engine"
$pyExe = "C:\Users\david\AppData\Local\Programs\Python\Python312\python.exe"

if (-not (Test-Path $pyExe)) {
    $pyCmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($pyCmd) { $pyExe = $pyCmd.Source }
}

Set-Location $workDir

function Test-TerminalHealth {
    try {
        $resp = Invoke-WebRequest -Uri "http://localhost:8503/_stcore/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        return ($resp.StatusCode -eq 200)
    } catch {
        return $false
    }
}

while ($true) {
    if (-not (Test-TerminalHealth)) {
        $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        Add-Content -Path "$workDir\server.log" -Value "[$timestamp] Watchdog: Servidor inactivo en puerto 8503. Iniciando proceso..." -ErrorAction SilentlyContinue

        # Limpieza de posibles procesos residuales ocupando el puerto (excluyendo PID 0)
        $connections = Get-NetTCPConnection -LocalPort 8503 -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -gt 0 }
        if ($connections) {
            $connections | ForEach-Object {
                Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue
            }
            Start-Sleep -Seconds 1
        }

        # Lanzamiento nativo silencioso de Streamlit (array de argumentos estricto)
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

        # Esperar confirmacion de disponibilidad
        for ($i = 0; $i -lt 15; $i++) {
            Start-Sleep -Seconds 1
            if (Test-TerminalHealth) {
                Add-Content -Path "$workDir\server.log" -Value "[$timestamp] Watchdog: Servidor activo y verificado en http://localhost:8503." -ErrorAction SilentlyContinue
                break
            }
        }
    }

    Start-Sleep -Seconds 10
}
