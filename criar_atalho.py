"""
Cria o atalho do Capturador de Notas de Compras e DANFE na Área de Trabalho
"""

import os
import subprocess

def criar_atalho():
    desktop = os.path.join(os.environ["USERPROFILE"], "Desktop")
    app_dir = r"D:\PROGRAMACOES\ICOMPANY\CAPTURADOR_NOTAS_COMPRAS"
    bat_path = os.path.join(app_dir, "INICIAR_APP.bat")
    shortcut_path = os.path.join(desktop, "iCompany - Notas de Compras e DANFE.lnk")
    
    icon_path = r"C:\Program Files (x86)\InfoCom\iCompany\iCompany.ico"
    if not os.path.exists(icon_path):
        icon_path = os.path.join(app_dir, "assets", "logo_ln_icon.png")

    ps_cmd = f"""
    $WshShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WshShell.CreateShortcut('{shortcut_path}')
    $Shortcut.TargetPath = '{bat_path}'
    $Shortcut.WorkingDirectory = '{app_dir}'
    $Shortcut.IconLocation = '{icon_path}, 0'
    $Shortcut.Description = 'Consulta de Compras e Emissão de DANFE - iCompany ERP'
    $Shortcut.Save()
    """
    
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
    if res.returncode == 0 and os.path.exists(shortcut_path):
        print(f"Atalho criado com sucesso na Área de Trabalho: {shortcut_path}")
    else:
        print("Erro criando atalho:", res.stderr)

if __name__ == "__main__":
    criar_atalho()
