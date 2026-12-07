# -*- coding: utf-8 -*-
"""
Ajout / retrait du pont dans la configuration d'OpenCode (opencode.json / .jsonc).

Principes :
  - on FUSIONNE : les autres serveurs MCP et reglages ne sont pas touches ;
  - sauvegarde .bak horodatee avant toute modification ;
  - fichier deja invalide -> on s'arrete et on indique la ligne fautive ;
  - l'entree est ecrite dans le format que le fichier utilise deja :
      ancien format  "mcp": { "<nom>": {...} }          (timeout en ms)
      format 2.x     "mcp": { "servers": { "<nom>": {...} } }  (timeout.execution)
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

NOM_SERVEUR = "bridge-open-claude"
MARGE_TIMEOUT_S = 60  # timeout OpenCode = delai_attente + marge


class ErreurConfigOpenCode(Exception):
    pass


# ---------------------------------------------------------------------------
# Emplacements et version
# ---------------------------------------------------------------------------

def dossier_config_globale() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "opencode"


def fichier_config_globale() -> Path:
    """Meme regle qu'OpenCode : le dernier existant de opencode.json / opencode.jsonc."""
    d = dossier_config_globale()
    existants = [d / n for n in ("opencode.json", "opencode.jsonc") if (d / n).is_file()]
    return existants[-1] if existants else d / "opencode.json"


def fichier_config_projet(projet: str | Path) -> Path:
    p = Path(projet)
    for c in (p / "opencode.json", p / "opencode.jsonc", p / ".opencode" / "opencode.json",
              p / ".opencode" / "opencode.jsonc"):
        if c.is_file():
            return c
    return p / "opencode.json"


def trouver_opencode() -> str | None:
    return shutil.which("opencode")


def version_opencode() -> tuple[int, ...] | None:
    exe = trouver_opencode()
    if not exe:
        return None
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", r.stdout + r.stderr)
    return tuple(int(x) for x in m.groups()) if m else None


# ---------------------------------------------------------------------------
# JSONC
# ---------------------------------------------------------------------------

def _retirer_commentaires(texte: str) -> tuple[str, bool]:
    """Remplace les commentaires // et /* */ par des espaces (les numeros de ligne restent justes)
    et retire les virgules finales. Renvoie (json, il_y_avait_des_commentaires)."""
    res, i, n, dans_chaine, commentaires = [], 0, len(texte), False, False
    while i < n:
        c = texte[i]
        if dans_chaine:
            res.append(c)
            if c == "\\" and i + 1 < n:
                res.append(texte[i + 1])
                i += 1
            elif c == '"':
                dans_chaine = False
        elif c == '"':
            dans_chaine = True
            res.append(c)
        elif texte.startswith("//", i):
            commentaires = True
            while i < n and texte[i] != "\n":
                res.append(" ")
                i += 1
            continue
        elif texte.startswith("/*", i):
            commentaires = True
            fin = texte.find("*/", i + 2)
            fin = n if fin < 0 else fin + 2
            res.append(re.sub(r"[^\n]", " ", texte[i:fin]))
            i = fin
            continue
        else:
            res.append(c)
        i += 1
    return "".join(res), commentaires


def lire(fichier: Path) -> tuple[dict, bool]:
    """Lit un opencode.json(c). Renvoie (donnees, avait_des_commentaires)."""
    if not fichier.exists():
        return {}, False
    brut = fichier.read_text(encoding="utf-8-sig")
    if not brut.strip():
        return {}, False
    texte, commentaires = _retirer_commentaires(brut)
    try:
        donnees = json.loads(texte)
    except json.JSONDecodeError as e:
        try:  # JSONC tolere les virgules finales : second essai sans elles
            donnees = json.loads(re.sub(r",(\s*[}\]])", r" \1", texte))
        except json.JSONDecodeError:
            _signaler_invalide(fichier, brut, e)
    if not isinstance(donnees, dict):
        raise ErreurConfigOpenCode(f"{fichier} : la racine doit etre un objet {{...}}.")
    return donnees, commentaires


def _signaler_invalide(fichier: Path, brut: str, e: json.JSONDecodeError) -> None:
    lignes = brut.splitlines()
    ligne = lignes[e.lineno - 1] if 0 < e.lineno <= len(lignes) else ""
    raise ErreurConfigOpenCode(
        f"{fichier} est invalide (ligne {e.lineno}, colonne {e.colno} : {e.msg}).\n"
        f"    {ligne.strip()}\n"
        "OpenCode ignore ce fichier tant qu'il n'est pas corrige. Corrige-le puis recommence."
    ) from None


def _sauvegarder(fichier: Path) -> Path | None:
    if not fichier.exists():
        return None
    bak = fichier.with_name(f"{fichier.name}.bak-{datetime.now():%Y%m%d-%H%M%S}")
    shutil.copy2(fichier, bak)
    return bak


def _ecrire(fichier: Path, donnees: dict) -> None:
    fichier.parent.mkdir(parents=True, exist_ok=True)
    tmp = fichier.with_name(fichier.name + ".tmp")
    tmp.write_text(json.dumps(donnees, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, fichier)


# ---------------------------------------------------------------------------
# Ajout / retrait
# ---------------------------------------------------------------------------

def _format_v2(mcp: dict) -> bool:
    return isinstance(mcp.get("servers"), dict)


def entree_serveur(commande: list[str], delai_attente: int, v2: bool, version: tuple[int, ...] | None) -> dict:
    timeout_ms = (delai_attente + MARGE_TIMEOUT_S) * 1000
    entree: dict = {"type": "local", "command": list(commande)}
    if v2:
        entree["timeout"] = {"startup": 30000, "catalog": 30000, "execution": timeout_ms}
    else:
        entree["enabled"] = True
        entree["timeout"] = timeout_ms
    # codemode (OpenCode 2.x) : outils caches derriere un outil "execute" ; les petits modeles
    # locaux n'arrivent pas a l'utiliser -> on le coupe. Inconnu des versions 1.x.
    if version is None or version[0] >= 2:
        entree["codemode"] = False
    return entree


def ajouter_pont(fichier: Path, commande: list[str], delai_attente: int,
                 version: tuple[int, ...] | None = None) -> dict:
    """Ajoute ou met a jour l'entree du pont. Renvoie un compte rendu."""
    donnees, commentaires = lire(fichier)
    mcp = donnees.setdefault("mcp", {})
    if not isinstance(mcp, dict):
        raise ErreurConfigOpenCode(f"{fichier} : la cle 'mcp' doit etre un objet.")
    # fichier neuf (aucun serveur) -> format 2.x si OpenCode 2.x
    v2 = _format_v2(mcp) or (not mcp and (version is None or version[0] >= 2))
    entree = entree_serveur(commande, delai_attente, v2, version)
    if v2:
        mcp.setdefault("servers", {})
        ancienne = mcp["servers"].get(NOM_SERVEUR)
        mcp.pop(NOM_SERVEUR, None)  # doublon eventuel a l'ancien format
        mcp["servers"][NOM_SERVEUR] = {**(ancienne or {}), **entree}
    else:
        ancienne = mcp.get(NOM_SERVEUR)
        mcp[NOM_SERVEUR] = {**(ancienne or {}), **entree}
    bak = _sauvegarder(fichier)
    _ecrire(fichier, donnees)
    return {"fichier": str(fichier), "sauvegarde": str(bak) if bak else None, "format": "2.x" if v2 else "ancien",
            "mise_a_jour": ancienne is not None, "commentaires_perdus": commentaires,
            "timeout_ms": (delai_attente + MARGE_TIMEOUT_S) * 1000}


def retirer_pont(fichier: Path) -> dict:
    if not fichier.exists():
        return {"fichier": str(fichier), "retire": False}
    donnees, commentaires = lire(fichier)
    mcp = donnees.get("mcp")
    retire = False
    if isinstance(mcp, dict):
        if mcp.pop(NOM_SERVEUR, None) is not None:
            retire = True
        if isinstance(mcp.get("servers"), dict) and mcp["servers"].pop(NOM_SERVEUR, None) is not None:
            retire = True
    if not retire:
        return {"fichier": str(fichier), "retire": False}
    bak = _sauvegarder(fichier)
    _ecrire(fichier, donnees)
    return {"fichier": str(fichier), "retire": True, "sauvegarde": str(bak), "commentaires_perdus": commentaires}


def entree_actuelle(fichier: Path) -> dict | None:
    """L'entree du pont telle qu'elle est dans le fichier (None si absente)."""
    donnees, _ = lire(fichier)
    mcp = donnees.get("mcp") or {}
    if isinstance(mcp.get("servers"), dict) and NOM_SERVEUR in mcp["servers"]:
        return mcp["servers"][NOM_SERVEUR]
    return mcp.get(NOM_SERVEUR)
