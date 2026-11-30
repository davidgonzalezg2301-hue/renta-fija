"""
Detiene el Motor Cuantitativo de Renta Fija en segundo plano (puerto 8503).
"""

import os
import subprocess
import sys


def stop_engine():
    try:
        ps_cmd = (
            "$conns = Get-NetTCPConnection -LocalPort 8503 -ErrorAction SilentlyContinue; "
            "if ($conns) { "
            "   $pids = $conns | Select-Object -ExpandProperty OwningProcess -Unique; "
            "   foreach ($p in $pids) { Stop-Process -Id $p -Force -ErrorAction SilentlyContinue }; "
            "   [System.Windows.Forms.MessageBox]::Show('El Motor Cuantitativo de Renta Fija ha sido detenido correctamente.', 'Motor Cuantitativo', 'OK', 'Information') "
            "} else { "
            "   [System.Windows.Forms.MessageBox]::Show('El servidor de Renta Fija ya no estaba en ejecución.', 'Motor Cuantitativo', 'OK', 'Information') "
            "}"
        )
        full_ps = f"Add-Type -AssemblyName System.Windows.Forms; {ps_cmd}"
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", full_ps],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
        )
    except Exception as e:
        print(f"Error al detener el servidor: {e}", file=sys.stderr)


if __name__ == "__main__":
    stop_engine()
