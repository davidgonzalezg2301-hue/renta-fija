import os
import subprocess

def configure_shortcuts():
    project_dir = os.path.abspath(os.path.dirname(__file__))
    vbs_launch = os.path.join(project_dir, "launch_terminal.vbs")
    vbs_stop = os.path.join(project_dir, "stop_terminal.vbs")

    ps_script = f"""
    $desktop = [Environment]::GetFolderPath('Desktop')
    $wshShell = New-Object -ComObject WScript.Shell

    # 1. Acceso Directo Principal: Renta Fija.lnk
    $path1 = Join-Path $desktop 'Renta Fija.lnk'
    $s1 = $wshShell.CreateShortcut($path1)
    $s1.TargetPath = 'C:\\Windows\\System32\\wscript.exe'
    $s1.Arguments = '"{vbs_launch}"'
    $s1.WorkingDirectory = '{project_dir}'
    $s1.Description = 'Motor Cuantitativo de Renta Fija (Segundo Plano Permanente)'
    $s1.IconLocation = 'shell32.dll,24'
    $s1.WindowStyle = 7
    $s1.Save()

    # 2. Acceso Directo de Detencion: Detener Renta Fija.lnk
    $path2 = Join-Path $desktop 'Detener Renta Fija.lnk'
    $s2 = $wshShell.CreateShortcut($path2)
    $s2.TargetPath = 'C:\\Windows\\System32\\wscript.exe'
    $s2.Arguments = '"{vbs_stop}"'
    $s2.WorkingDirectory = '{project_dir}'
    $s2.Description = 'Detiene el proceso en segundo plano de Renta Fija'
    $s2.IconLocation = 'shell32.dll,27'
    $s2.WindowStyle = 7
    $s2.Save()

    Write-Output "SHORTCUTS_CONFIGURED"
    """

    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        text=True,
        check=True
    )
    print(res.stdout.strip())

if __name__ == "__main__":
    configure_shortcuts()
