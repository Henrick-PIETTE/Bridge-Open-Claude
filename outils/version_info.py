# -*- coding: utf-8 -*-
"""Genere version_info.txt (proprietes Windows de l'exe) a partir de pont_claude.__version__.
Usage : python outils/version_info.py  -> affiche la version sur stdout."""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pont_claude import __version__  # noqa: E402

nums = tuple(int(x) for x in __version__.split(".")) + (0,)
modele = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={nums}, prodvers={nums}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040C04B0', [
      StringStruct('CompanyName', 'Bridge-Open-Claude'),
      StringStruct('FileDescription', 'Pont MCP OpenCode vers Claude Code'),
      StringStruct('FileVersion', '{__version__}'),
      StringStruct('ProductName', 'Bridge-Open-Claude'),
      StringStruct('ProductVersion', '{__version__}')])]),
    VarFileInfo([VarStruct('Translation', [0x040C, 1200])])
  ]
)
"""
(RACINE / "version_info.txt").write_text(modele, encoding="utf-8")
print(__version__)
