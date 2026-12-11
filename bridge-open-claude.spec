# -*- mode: python ; coding: utf-8 -*-
# Spec PyInstaller (onedir) : DEUX executables qui partagent les memes bibliotheques.
#   bridge-open-claude.exe         console  : serveur MCP (OpenCode), --test, --installer...
#   bridge-open-claude-config.exe  fenetre  : outil de configuration (menu Demarrer, installateur)
# Compiler avec build.ps1.

caches = ["win32com.client", "pythoncom", "tkinter"]
icone = "pont_claude/assets/app.ico"
# l'icone est aussi embarquee comme donnee pour que la fenetre (gui.py) la charge a l'execution
icone_data = [("pont_claude/assets/app.ico", "assets")]

serveur = Analysis(["bridge_open_claude.py"], datas=icone_data, hiddenimports=caches, excludes=["pytest"])
config = Analysis(["bridge_open_claude_config.py"], datas=icone_data, hiddenimports=caches, excludes=["pytest"])

exe_serveur = EXE(
    PYZ(serveur.pure), serveur.scripts, [], exclude_binaries=True,
    name="bridge-open-claude", console=True, upx=False,
    version="version_info.txt", icon=icone,
)
exe_config = EXE(
    PYZ(config.pure), config.scripts, [], exclude_binaries=True,
    name="bridge-open-claude-config", console=False, upx=False,
    version="version_info.txt", icon=icone,
)

COLLECT(
    exe_serveur, serveur.binaries, serveur.datas,
    exe_config, config.binaries, config.datas,
    name="bridge-open-claude", upx=False,
)
