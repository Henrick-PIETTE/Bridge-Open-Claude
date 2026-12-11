# -*- coding: utf-8 -*-
"""
Regles de delegation pour le modele local, ajoutees dans l'AGENTS.md d'un projet
entre deux balises : une reinstallation met le bloc a jour, la desinstallation le retire,
le reste du fichier n'est jamais touche.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

DEBUT = "<!-- bridge-open-claude:debut (bloc gere par Bridge-Open-Claude, ne pas modifier) -->"
FIN = "<!-- bridge-open-claude:fin -->"

REGLES = """# Règles de délégation vers Claude Code

Tu es un modèle local avec le serveur MCP `bridge-open-claude`, qui envoie une tâche à Claude Code (bien plus puissant, mais payant). Confie-lui ce qui dépasse ton contexte ou tes capacités.

## Fais toi-même
Questions simples, petites modifications, lecture de quelques fichiers, appels directs aux outils Ghidra/x64dbg pour récupérer des données (fonctions, désassemblage, registres).

## Confie à Claude (`confier_a_claude`)
Gros volume de code décompilé/désassemblé à analyser, refactoring ou écriture sur plusieurs fichiers, bug non résolu après 2 essais, tâche qui dépasse ton contexte.

## Rédiger la tâche
Claude ne voit pas ta conversation : la consigne doit tenir seule — (1) objectif en une phrase, (2) les données (colle le code, ou écris-le dans un fichier du projet et donne son chemin), (3) format de réponse attendu. `modele` : `haiku` (simple), `sonnet` (défaut), `opus` (très difficile).

## Suivi
- Tâche longue (>10 min) : `lancer_tache_claude`, puis `etat_tache_claude`.
- Si `confier_a_claude` renvoie un numéro sans résultat, Claude continue : récupère plus tard avec `etat_tache_claude` (ne relance pas).
- Suite sur le même sujet : `continuer_avec_claude` avec le session_id reçu.
- `lister_taches_claude` : tâches récentes et coûts ; `annuler_tache_claude` : arrêter une tâche.
"""


def bloc() -> str:
    return f"{DEBUT}\n{REGLES.rstrip()}\n{FIN}\n"


_MOTIF = re.compile(re.escape(DEBUT) + r".*?" + re.escape(FIN) + r"\n?", re.S)


def _ecrire(fichier: Path, texte: str) -> None:
    tmp = fichier.with_name(fichier.name + ".tmp")
    tmp.write_text(texte, encoding="utf-8")
    os.replace(tmp, fichier)


def ajouter_regles(projet: str | Path) -> dict:
    fichier = Path(projet) / "AGENTS.md"
    if not Path(projet).is_dir():
        raise ValueError(f"Dossier projet introuvable : {projet}")
    texte = fichier.read_text(encoding="utf-8-sig") if fichier.exists() else ""
    if _MOTIF.search(texte):
        nouveau, action = _MOTIF.sub(lambda _: bloc(), texte, count=1), "mis a jour"
    else:
        sep = "" if not texte else ("\n" if texte.endswith("\n") else "\n\n")
        nouveau, action = texte + sep + bloc(), "ajoute"
    if nouveau != texte:
        _ecrire(fichier, nouveau)
    return {"fichier": str(fichier), "action": action}


def retirer_regles(projet: str | Path) -> dict:
    fichier = Path(projet) / "AGENTS.md"
    if not fichier.exists():
        return {"fichier": str(fichier), "retire": False}
    texte = fichier.read_text(encoding="utf-8-sig")
    if not _MOTIF.search(texte):
        return {"fichier": str(fichier), "retire": False}
    nouveau = _MOTIF.sub("", texte).rstrip() + "\n"
    if not nouveau.strip():
        fichier.unlink()  # le fichier ne contenait que notre bloc
        return {"fichier": str(fichier), "retire": True, "supprime": True}
    _ecrire(fichier, nouveau)
    return {"fichier": str(fichier), "retire": True}


def regles_presentes(projet: str | Path) -> bool:
    fichier = Path(projet) / "AGENTS.md"
    return fichier.exists() and bool(_MOTIF.search(fichier.read_text(encoding="utf-8-sig")))
