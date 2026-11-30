# ===============================================================================
# MOTOR CUANTITATIVO DE RENTA FIJA - DETENCION COMPLETA Y LIMPIA
# ===============================================================================

Add-Type -AssemblyName System.Windows.Forms

# 1. Detener el Watchdog de Renta Fija
$watchdogs = Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -and $_.CommandLine -like "*fixed_income_engine\watchdog.ps1*" }
if ($watchdogs) {
    $watchdogs | ForEach-Object {
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    }
}

# 2. Detener el proceso en el puerto 8503
$conns = Get-NetTCPConnection -LocalPort 8503 -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -gt 0 }
if ($conns) {
    $pids = $conns | Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($p in $pids) {
        Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
    }
    [System.Windows.Forms.MessageBox]::Show(
        "El Motor Cuantitativo de Renta Fija se ha detenido correctamente.",
        "Motor Cuantitativo de Renta Fija",
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Information
    )
} else {
    [System.Windows.Forms.MessageBox]::Show(
        "El servidor de Renta Fija ya no estaba en ejecucion.",
        "Motor Cuantitativo de Renta Fija",
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Information
    )
}
