# -*- coding: utf-8 -*-
"""
Diagnostic : bridge-open-claude.exe --test [--reel]

Verifie, dans l'ordre : reglages, Claude Code (present + connecte), OpenCode (present +
pont declare correctement), demarrage du serveur MCP. --reel ajoute un vrai appel a Claude
(modele haiku, quelques centimes).
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import opencode_config
from .config import charger_config
from .installation import commande_serveur

OUTILS_ATTENDUS = {"confier_a_claude", "continuer_avec_claude", "lancer_tache_claude",
                   "etat_tache_claude", "lister_taches_claude", "annuler_tache_claude"}


@dataclass
class Verif:
    nom: str
    ok: bool | None  # None = avertissement
    detail: str = ""


def _env_propre() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"))}


def _executer(cmd: list[str], delai: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=delai, env=_env_propre(),
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def verifier_tout(reel: bool = False, avec_serveur: bool = True) -> list[Verif]:
    res: list[Verif] = []

    # 1. reglages
    try:
        cfg = charger_config()
        res.append(Verif("Reglages", True, cfg.fichier_config or "valeurs par defaut (pas de bridge.toml)"))
    except Exception as e:  # noqa: BLE001
        res.append(Verif("Reglages", False, str(e)))
        return res
    if cfg.dossier_par_defaut and Path(cfg.dossier_par_defaut).is_dir():
        res.append(Verif("Dossier de travail", True, cfg.dossier_par_defaut))
    else:
        res.append(Verif("Dossier de travail", False, f"introuvable : '{cfg.dossier_par_defaut}'"))

    # 2. Claude Code
    from .taches import GestionnaireTaches
    try:
        claude = GestionnaireTaches(cfg).trouver_claude()
        v = _executer([claude, "--version"])
        res.append(Verif("Claude Code installe", v.returncode == 0, f"{v.stdout.strip()} ({claude})"))
        a = _executer([claude, "auth", "status"])
        try:
            statut = json.loads(a.stdout)
            connecte = bool(statut.get("loggedIn"))
            res.append(Verif("Claude Code connecte", connecte,
                             statut.get("authMethod", "") if connecte else "lancez 'claude' puis /login"))
        except json.JSONDecodeError:
            res.append(Verif("Claude Code connecte", None, "etat de connexion illisible"))
    except Exception as e:  # noqa: BLE001
        res.append(Verif("Claude Code installe", False, str(e)))

    # 3. OpenCode
    version = opencode_config.version_opencode()
    if version:
        res.append(Verif("OpenCode installe", True, "v" + ".".join(map(str, version))))
    else:
        res.append(Verif("OpenCode installe", None, "commande 'opencode' introuvable dans le PATH"))
    fichier = opencode_config.fichier_config_globale()
    try:
        entree = opencode_config.entree_actuelle(fichier)
        if entree is None:
            res.append(Verif("Pont declare dans OpenCode", False, f"absent de {fichier} : cliquez sur Enregistrer"))
        else:
            res.append(Verif("Pont declare dans OpenCode", True, str(fichier)))
            cmd = entree.get("command") or []
            res.append(Verif("Chemin de l'exe dans OpenCode", bool(cmd) and Path(cmd[0]).is_file(),
                             cmd[0] if cmd else "commande vide"))
            t = entree.get("timeout")
            t_exec = t.get("execution") if isinstance(t, dict) else t
            mini = cfg.delai_attente * 1000
            res.append(Verif("Timeout OpenCode", bool(t_exec) and t_exec > mini,
                             f"{t_exec} ms (doit depasser delai_attente = {mini} ms)"))
            if version and version[0] >= 2:
                res.append(Verif("codemode coupe", entree.get("codemode") is False,
                                 "ok" if entree.get("codemode") is False else
                                 "codemode actif : les petits modeles n'arriveront pas a appeler le pont"))
    except opencode_config.ErreurConfigOpenCode as e:
        res.append(Verif("Config OpenCode lisible", False, str(e)))

    # 4. serveur MCP
    if avec_serveur:
        res.append(_verifier_serveur(reel, cfg.dossier_par_defaut))
    return res


def _verifier_serveur(reel: bool, dossier: str) -> Verif:
    import anyio
    from mcp.client.client import Client
    from mcp.client.stdio import StdioServerParameters

    cmd = commande_serveur()

    async def essai() -> Verif:
        params = StdioServerParameters(command=cmd[0], args=cmd[1:], env=_env_propre(), cwd=tempfile.gettempdir())
        with anyio.fail_after(300 if reel else 60):
            async with Client(params) as client:
                noms = {t.name for t in (await client.list_tools()).tools}
                if noms != OUTILS_ATTENDUS:
                    return Verif("Serveur MCP", False, f"outils inattendus : {sorted(noms)}")
                if not reel:
                    return Verif("Serveur MCP", True, f"{len(noms)} outils")
                r = await client.call_tool("confier_a_claude", {
                    "tache": "Reponds uniquement par le mot : PONT-OK", "dossier": dossier, "modele": "haiku"})
                texte = "".join(getattr(c, "text", "") for c in r.content)
                return Verif("Appel reel a Claude", "PONT-OK" in texte, texte[:300])

    try:
        return anyio.run(essai)
    except Exception as e:  # noqa: BLE001
        return Verif("Serveur MCP", False, f"{type(e).__name__} : {e}")


def rapport_texte(res: list[Verif]) -> str:
    sym = {True: "[OK]   ", False: "[ECHEC]", None: "[ATTN] "}
    lignes = [f"{sym[v.ok]} {v.nom} : {v.detail}" for v in res]
    echecs = sum(1 for v in res if v.ok is False)
    lignes.append("")
    lignes.append("Tout est pret." if echecs == 0 else f"{echecs} probleme(s) a corriger.")
    return "\n".join(lignes)
