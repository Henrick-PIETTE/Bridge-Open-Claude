# -*- coding: utf-8 -*-
"""
Mode "executeur" : bridge-open-claude.exe --executer <numero>.json

Ce processus est demarre par WMI (donc HORS du job Windows d'OpenCode et hors de
l'arbre de processus du pont). Il lance claude avec les redirections de fichiers,
attend la fin et note le code de retour dans <numero>.fin.json.
Ainsi, fermer OpenCode ne tue pas une tache en cours.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def executer(fichier_etat: str) -> int:
    etat = Path(fichier_etat)
    info = json.loads(etat.read_text(encoding="utf-8"))
    base = etat.with_suffix("")  # ...\<numero>
    consigne = base.with_name(base.name + ".consigne.txt")
    sortie = base.with_name(base.name + ".sortie.json")
    erreurs = base.with_name(base.name + ".erreurs.txt")
    fin = base.with_name(base.name + ".fin.json")

    if os.name == "nt" and getattr(sys, "frozen", False):
        import ctypes
        ctypes.WinDLL("kernel32").SetDllDirectoryW(None)

    code = -1
    try:
        with open(consigne, "rb") as e, open(sortie, "wb") as s, open(erreurs, "wb") as r:
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            code = subprocess.run(info["commande"], stdin=e, stdout=s, stderr=r,
                                  cwd=info["dossier"], creationflags=flags).returncode
    except Exception as exc:  # noqa: BLE001
        with open(erreurs, "a", encoding="utf-8") as r:
            r.write(f"\n[executeur du pont] impossible de lancer Claude : {exc}\n")
    tmp = fin.with_suffix(".tmp")
    tmp.write_text(json.dumps({"code_retour": code}), encoding="utf-8")
    os.replace(tmp, fin)
    return 0
