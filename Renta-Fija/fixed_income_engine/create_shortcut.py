import os
import subprocess
import sys


def create_permanent_desktop_shortcuts():
    project_dir = os.path.abspath(os.path.dirname(__file__))
    vbs_launch = os.path.join(project_dir, "launch_silent.vbs")
    vbs_stop = os.path.join(project_dir, "stop_silent.vbs")

    ps_script = f"""
    $desktop = [Environment]::GetFolderPath('Desktop')
    $wshShell = New-Object -ComObject WScript.Shell

    # 1. Acceso Directo de Inicio en Segundo Plano (Sin Consola)
    $shortcutPath = Join-Path $desktop 'Motor Cuantitativo de Renta Fija.lnk'
    $shortcut = $wshShell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = 'wscript.exe'
    $shortcut.Arguments = '"{vbs_launch}"'
    $shortcut.WorkingDirectory = '{project_dir}'
    $shortcut.Description = 'Motor Cuantitativo de Renta Fija (Segundo Plano sin Consola)'
    $shortcut.IconLocation = 'shell32.dll,24'
    $shortcut.WindowStyle = 7  # Minimized / Hidden
    $shortcut.Save()

    # 2. Acceso Directo para Detener el Servidor
    $stopShortcutPath = Join-Path $desktop 'Detener Motor Renta Fija.lnk'
    $stopShortcut = $wshShell.CreateShortcut($stopShortcutPath)
    $stopShortcut.TargetPath = 'wscript.exe'
    $stopShortcut.Arguments = '"{vbs_stop}"'
    $stopShortcut.WorkingDirectory = '{project_dir}'
    $stopShortcut.Description = 'Detiene el proceso en segundo plano de Renta Fija'
    $stopShortcut.IconLocation = 'shell32.dll,27'
    $stopShortcut.WindowStyle = 7
    $stopShortcut.Save()

    Write-Output "CREADOS CON EXITO"
    """

    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            capture_output=True,
            text=True,
            check=True,
        )
        print(f"[OK] Accesos directos permanentes configurados en el Escritorio (Sin Consola):\n     -> {res.stdout.strip()}")
    except Exception as e:
        print(f"[AVISO] Configuración de acceso directo vía PowerShell: {e}", file=sys.stderr)


if __name__ == "__main__":
    create_permanent_desktop_shortcuts()
