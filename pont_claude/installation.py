# -*- coding: utf-8 -*-
"""
Installation / desinstallation du pont dans OpenCode (utilise par la fenetre de configuration,
la ligne de commande et l'installateur setup.exe).

Ce qui a ete modifie est note dans %LOCALAPPDATA%\\BridgeOpenClaude\\installation.json,
pour que la desinstallation retire exactement ce qui a ete ajoute.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from . import agents_md, opencode_config
from .config import Config, chemin_config, dossier_application, ecrire_config

NOM_EXE_SERVEUR = "bridge-open-claude.exe"


def dossier_etat() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "BridgeOpenClaude"


def fichier_etat() -> Path:
    return dossier_etat() / "installation.json"


def lire_etat() -> dict:
    f = fichier_etat()
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {"configs_opencode": [], "projets_agents": []}


def _ecrire_etat(etat: dict) -> None:
    f = fichier_etat()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(etat, ensure_ascii=False, indent=2), encoding="utf-8")


def commande_serveur() -> list[str]:
    """Commande qu'OpenCode doit lancer pour demarrer le pont sur CETTE machine."""
    if getattr(sys, "frozen", False):
        return [str(dossier_application() / NOM_EXE_SERVEUR)]
    return [sys.executable, str(dossier_application() / "bridge_open_claude.py")]


def installer(cfg: Config, fichier_opencode: Path | None = None,
              projets_agents: list[str] | None = None) -> list[str]:
    """Enregistre bridge.toml, declare le pont dans OpenCode, ajoute les regles AGENTS.md.
    Renvoie un compte rendu ligne par ligne. Leve une exception si un fichier est invalide
    (rien n'est alors modifie dans ce fichier)."""
    compte_rendu = []
    fichier_opencode = fichier_opencode or opencode_config.fichier_config_globale()

    # verifier le opencode.json AVANT d'ecrire quoi que ce soit
    opencode_config.lire(fichier_opencode)

    chemin = ecrire_config(cfg)
    compte_rendu.append(f"Reglages enregistres : {chemin}")

    version = opencode_config.version_opencode()
    r = opencode_config.ajouter_pont(fichier_opencode, commande_serveur(), cfg.delai_attente, version)
    compte_rendu.append(
        f"OpenCode : pont {'mis a jour' if r['mise_a_jour'] else 'ajoute'} dans {r['fichier']} "
        f"(format {r['format']}, timeout {r['timeout_ms']} ms, codemode coupe)"
    )
    if r["sauvegarde"]:
        compte_rendu.append(f"  sauvegarde : {r['sauvegarde']}")
    if r["commentaires_perdus"]:
        compte_rendu.append("  attention : les commentaires du fichier n'ont pas pu etre conserves "
                            "(ils restent dans la sauvegarde).")

    etat = lire_etat()
    if r["fichier"] not in etat["configs_opencode"]:
        etat["configs_opencode"].append(r["fichier"])

    for projet in projets_agents or []:
        a = agents_md.ajouter_regles(projet)
        compte_rendu.append(f"Regles de delegation ({a['action']}) : {a['fichier']}")
        if str(Path(projet)) not in etat["projets_agents"]:
            etat["projets_agents"].append(str(Path(projet)))

    etat.update(exe=commande_serveur()[0], config=str(chemin),
                date=datetime.now().isoformat(timespec="seconds"))
    _ecrire_etat(etat)
    compte_rendu.append("Relancez OpenCode (ou 'opencode reload') pour prendre en compte le pont.")
    return compte_rendu


def desinstaller(supprimer_donnees: bool = False) -> list[str]:
    """Retire le pont de toutes les configs OpenCode et AGENTS.md modifiees.
    Ne s'arrete pas sur une erreur : chaque probleme est note dans le compte rendu."""
    compte_rendu = []
    etat = lire_etat()

    configs = list(dict.fromkeys(etat.get("configs_opencode", []) +
                                 [str(opencode_config.fichier_config_globale())]))
    for f in configs:
        try:
            r = opencode_config.retirer_pont(Path(f))
            if r["retire"]:
                compte_rendu.append(f"OpenCode : pont retire de {f} (sauvegarde : {r['sauvegarde']})")
        except opencode_config.ErreurConfigOpenCode as e:
            compte_rendu.append(f"A FAIRE A LA MAIN : {e}")
        except OSError as e:
            compte_rendu.append(f"Impossible de modifier {f} : {e}")

    for projet in etat.get("projets_agents", []):
        try:
            r = agents_md.retirer_regles(projet)
            if r["retire"]:
                compte_rendu.append(f"Regles de delegation retirees : {r['fichier']}")
        except OSError as e:
            compte_rendu.append(f"Impossible de modifier {projet}\\AGENTS.md : {e}")

    if supprimer_donnees:
        for chemin in (dossier_application() / "taches_claude", chemin_config()):
            try:
                if chemin.is_dir():
                    shutil.rmtree(chemin)
                elif chemin.exists():
                    chemin.unlink()
                else:
                    continue
                compte_rendu.append(f"Supprime : {chemin}")
            except OSError as e:
                compte_rendu.append(f"Impossible de supprimer {chemin} : {e}")
        shutil.rmtree(dossier_etat(), ignore_errors=True)
    else:
        etat["configs_opencode"], etat["projets_agents"] = [], []
        _ecrire_etat(etat)

    if not compte_rendu:
        compte_rendu.append("Rien a retirer : le pont n'etait declare nulle part.")
    return compte_rendu


def nettoyer_claude_code() -> list[str]:
    """Retire, par precaution, un serveur MCP 'bridge-open-claude' eventuellement declare dans
    Claude Code (`claude mcp`). Le pont n'y ecrit rien lui-meme : sans effet dans le cas normal,
    utile seulement si le serveur y a ete ajoute a la main. Ne leve jamais d'exception."""
    from .taches import _ENV_A_RETIRER, localiser_claude

    claude = localiser_claude()
    if claude is None:
        return ["Claude Code : commande 'claude' introuvable, verification MCP ignoree."]
    env = {k: v for k, v in os.environ.items() if not k.startswith(_ENV_A_RETIRER)}
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    compte_rendu, retire = [], False
    for portee in ("local", "user", "project"):
        try:
            p = subprocess.run([claude, "mcp", "remove", "bridge-open-claude", "-s", portee],
                               capture_output=True, text=True, env=env, timeout=30,
                               creationflags=flags)
        except (OSError, subprocess.TimeoutExpired) as e:
            compte_rendu.append(f"Claude Code (portee {portee}) : verification impossible ({e}).")
            continue
        if p.returncode == 0 and "remov" in (p.stdout + p.stderr).lower():
            compte_rendu.append(f"Claude Code : serveur 'bridge-open-claude' retire (portee {portee}).")
            retire = True
    if not retire and not compte_rendu:
        compte_rendu.append("Claude Code : aucun serveur 'bridge-open-claude' declare (rien a retirer).")
    return compte_rendu


def nettoyer_tout() -> list[str]:
    """Retrait complet : pont d'OpenCode + regles AGENTS.md + reglages + historique des taches,
    puis nettoyage defensif de Claude Code. Ne supprime pas les fichiers du programme : c'est le
    role du desinstalleur du setup (l'exe ne peut pas s'effacer pendant qu'il tourne)."""
    compte_rendu = ["--- Nettoyage complet"]
    compte_rendu += desinstaller(supprimer_donnees=True)
    compte_rendu += nettoyer_claude_code()
    return compte_rendu
