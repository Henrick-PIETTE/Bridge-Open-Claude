# -*- mode: python ; coding: utf-8 -*-
# Spec PyInstaller (onedir) : DEUX executables qui partagent les memes bibliotheques.
#   bridge-open-claude.exe         console  : serveur MCP (OpenCode), --test, --installer...
#   bridge-open-claude-config.exe  fenetre  : outil de configuration (menu Demarrer, installateur)
# Compiler avec build.ps1.

caches = ["win32com.client", "pythoncom", "tkinter"]

serveur = Analysis(["bridge_open_claude.py"], hiddenimports=caches, excludes=["pytest"])
config = Analysis(["bridge_open_claude_config.py"], hiddenimports=caches, excludes=["pytest"])

exe_serveur = EXE(
    PYZ(serveur.pure), serveur.scripts, [], exclude_binaries=True,
    name="bridge-open-claude", console=True, upx=False,
    version="version_info.txt",
)
exe_config = EXE(
    PYZ(config.pure), config.scripts, [], exclude_binaries=True,
    name="bridge-open-claude-config", console=False, upx=False,
    version="version_info.txt",
)

COLLECT(
    exe_serveur, serveur.binaries, serveur.datas,
    exe_config, config.binaries, config.datas,
    name="bridge-open-claude", upx=False,
)
