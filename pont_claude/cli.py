# -*- coding: utf-8 -*-
"""
Ligne de commande de bridge-open-claude.exe

  (sans argument)          serveur MCP (lance par OpenCode) ; double-clic -> fenetre de configuration
  --configurer             fenetre de configuration
  --installer --silencieux [options]   installation sans fenetre (deploiement scripte)
  --desinstaller [--silencieux] [--supprimer-donnees]
  --nettoyer-tout          retrait complet (OpenCode + Claude Code + reglages + historique)
  --test [--reel]          diagnostic complet
  --version
  --executer <fichier>     usage interne : execute une tache detachee
"""

from __future__ import annotations

import argparse
import sys

from . import __version__


def _parseur() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="bridge-open-claude", description="Pont OpenCode -> Claude Code (serveur MCP).")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--configurer", action="store_true", help="ouvrir la fenetre de configuration")
    g.add_argument("--installer", action="store_true", help="installer le pont dans OpenCode")
    g.add_argument("--desinstaller", action="store_true", help="retirer le pont d'OpenCode")
    g.add_argument("--nettoyer-tout", dest="nettoyer_tout", action="store_true",
                   help="retrait complet : OpenCode + Claude Code + reglages + historique")
    g.add_argument("--test", action="store_true", help="diagnostic complet")
    g.add_argument("--version", action="store_true")
    g.add_argument("--executer", metavar="FICHIER", help=argparse.SUPPRESS)
    p.add_argument("--silencieux", action="store_true", help="sans fenetre (avec --installer / --desinstaller)")
    p.add_argument("--reel", action="store_true", help="avec --test : vrai appel a Claude (haiku)")
    p.add_argument("--supprimer-donnees", action="store_true", help="avec --desinstaller : taches et reglages")
    o = p.add_argument_group("options de --installer --silencieux")
    o.add_argument("--dossier", help="dossier de travail par defaut de Claude")
    o.add_argument("--mode", help="plan | acceptEdits | dontAsk | auto | manual")
    o.add_argument("--modele", help="modele par defaut (haiku, sonnet, opus)")
    o.add_argument("--delai", type=int, help="attente maxi de confier_a_claude (s)")
    o.add_argument("--opencode-projet", metavar="DOSSIER", help="declarer le pont dans ce projet au lieu du global")
    o.add_argument("--agents", metavar="DOSSIER", action="append", default=[],
                   help="ajouter les regles de delegation a DOSSIER\\AGENTS.md (repetable)")
    return p


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv

    # chemin rapide : execution d'une tache (aucun import lourd)
    if len(argv) == 2 and argv[0] == "--executer":
        from .executeur import executer
        return executer(argv[1])

    # Sans argument : OpenCode branche des tubes sur stdin/stdout -> serveur MCP.
    # Un double-clic donne une vraie console -> on ouvre la fenetre de configuration.
    if not argv:
        if sys.stdin is not None and sys.stdin.isatty():
            from .gui import main as gui
            return gui()
        from .serveur import main as serveur
        serveur()
        return 0

    a = _parseur().parse_args(argv)

    if a.version:
        print(f"bridge-open-claude {__version__}")
        return 0

    if a.test:
        from .diagnostic import rapport_texte, verifier_tout
        res = verifier_tout(reel=a.reel)
        print(rapport_texte(res))
        return 1 if any(v.ok is False for v in res) else 0

    if a.configurer or ((a.installer or a.desinstaller) and not a.silencieux):
        from .gui import main as gui
        return gui()

    if a.installer:
        from pathlib import Path

        from .config import charger_config
        from .installation import installer
        from .opencode_config import ErreurConfigOpenCode, fichier_config_projet
        try:
            cfg = charger_config(avec_env=False)
            if a.dossier:
                cfg.dossier_par_defaut = a.dossier
            if a.mode:
                cfg.mode_permission = a.mode
            if a.modele is not None:
                cfg.modele = a.modele
            if a.delai:
                cfg.delai_attente = a.delai
            fichier = fichier_config_projet(a.opencode_projet) if a.opencode_projet else None
            for ligne in installer(cfg, fichier, [str(Path(x)) for x in a.agents]):
                print(ligne)
        except (ErreurConfigOpenCode, ValueError, OSError) as e:
            print(f"ECHEC : {e}", file=sys.stderr)
            return 1
        return 0

    if a.desinstaller:
        from .installation import desinstaller
        for ligne in desinstaller(supprimer_donnees=a.supprimer_donnees):
            print(ligne)
        return 0

    if a.nettoyer_tout:
        from .installation import nettoyer_tout
        for ligne in nettoyer_tout():
            print(ligne)
        return 0

    _parseur().print_help()
    return 0
