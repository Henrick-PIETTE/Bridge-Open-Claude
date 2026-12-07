# -*- coding: utf-8 -*-
"""
Lecture / ecriture des reglages.

Ordre de priorite (le premier gagne) :
  1. variables d'environnement PONT_*  (bloc "environment" du opencode.json)
  2. fichier bridge.toml               (a cote de l'exe, ou chemin donne par PONT_CONFIG)
  3. valeurs par defaut ci-dessous
"""

from __future__ import annotations

import os
import sys
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path


def dossier_application() -> Path:
    """Dossier de l'exe (version compilee) ou de la racine du projet (version script)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def chemin_config() -> Path:
    return Path(os.environ.get("PONT_CONFIG") or dossier_application() / "bridge.toml")


OUTILS_STANDARD = ["Read", "Grep", "Glob", "Edit", "Write", "WebSearch", "WebFetch", "Bash"]


@dataclass
class Config:
    dossier_par_defaut: str = ""
    dossiers_autorises: list[str] = field(default_factory=list)  # vide = seulement dossier_par_defaut
    mode_permission: str = "plan"
    outils_autorises: list[str] = field(
        default_factory=lambda: ["Read", "Grep", "Glob", "Edit", "Write", "WebSearch", "WebFetch"]
    )
    max_etapes: int = 30
    modele: str = ""                 # vide = modele par defaut de Claude Code
    modeles_autorises: list[str] = field(default_factory=lambda: ["haiku", "sonnet", "opus"])
    delai_attente: int = 900         # secondes : attente maxi de confier_a_claude
    delai_max_tache: int = 6 * 3600  # secondes : au-dela, une tache est arretee
    chemin_claude: str = ""          # vide = recherche automatique dans le PATH
    dossier_donnees: str = ""        # vide = <dossier de l'exe>\taches_claude
    fichier_config: str = ""         # informatif : fichier toml reellement lu (non enregistre)


# Modes acceptes par "claude --permission-mode" (Claude Code 2.1.x), sauf bypassPermissions.
# "default" (ancien nom) est converti en "manual".
MODES_VALIDES = {"plan", "acceptEdits", "manual", "dontAsk", "auto"}


def _liste(v: str) -> list[str]:
    return [o.strip() for o in v.split(",") if o.strip()]


# variable d'environnement -> (champ, conversion)
_ENV = {
    "PONT_DOSSIER": ("dossier_par_defaut", str),
    "PONT_DOSSIERS_AUTORISES": ("dossiers_autorises", lambda v: [d.strip() for d in v.split(";") if d.strip()]),
    "PONT_MODE": ("mode_permission", str),
    "PONT_OUTILS": ("outils_autorises", _liste),
    "PONT_MAX_ETAPES": ("max_etapes", int),
    "PONT_MODELE": ("modele", str),
    "PONT_MODELES": ("modeles_autorises", _liste),
    "PONT_DELAI_MAX": ("delai_attente", int),
    "PONT_DELAI_TACHE": ("delai_max_tache", int),
    "PONT_CLAUDE": ("chemin_claude", str),
    "PONT_DONNEES": ("dossier_donnees", str),
}

_LISTES = {"outils_autorises", "modeles_autorises", "dossiers_autorises"}
_ENTIERS = {"max_etapes", "delai_attente", "delai_max_tache"}


def charger_config(avec_env: bool = True, chemin: Path | None = None) -> Config:
    """avec_env=False : uniquement le fichier (utilise par l'outil de configuration)."""
    cfg = Config()
    chemin = chemin or chemin_config()
    if chemin.is_file():
        with chemin.open("rb") as f:
            try:
                donnees = tomllib.load(f)
            except tomllib.TOMLDecodeError as e:
                raise ValueError(f"{chemin} : fichier invalide ({e})") from None
        # cles a plat ou dans une section [pont]
        donnees = {**donnees.pop("pont", {}), **{k: v for k, v in donnees.items() if not isinstance(v, dict)}}
        for cle, valeur in donnees.items():
            if cle == "fichier_config" or not hasattr(cfg, cle):
                raise ValueError(f"{chemin} : reglage inconnu '{cle}'")
            if cle in _LISTES and isinstance(valeur, str):
                valeur = _liste(valeur)
            setattr(cfg, cle, valeur)
        cfg.fichier_config = str(chemin)

    if avec_env:
        for nom, (champ, conv) in _ENV.items():
            valeur = os.environ.get(nom)
            if valeur not in (None, ""):
                setattr(cfg, champ, conv(valeur))

    valider(cfg)
    return cfg


def valider(cfg: Config) -> None:
    if cfg.mode_permission == "bypassPermissions":  # garde-fou explicite
        raise ValueError("bypassPermissions est refuse par le pont.")
    if cfg.mode_permission == "default":
        cfg.mode_permission = "manual"
    if cfg.mode_permission not in MODES_VALIDES:
        raise ValueError(
            f"mode_permission '{cfg.mode_permission}' invalide (valeurs : {', '.join(sorted(MODES_VALIDES))})"
        )
    for nom in _ENTIERS:
        if not isinstance(getattr(cfg, nom), int) or getattr(cfg, nom) <= 0:
            raise ValueError(f"{nom} doit etre un entier positif")
    if cfg.modele and cfg.modeles_autorises and cfg.modele not in cfg.modeles_autorises:
        raise ValueError(f"modele '{cfg.modele}' absent de modeles_autorises {cfg.modeles_autorises}")


# ---------------------------------------------------------------------------
# Regles d'acces
# ---------------------------------------------------------------------------

def _normaliser(chemin: str) -> str:
    return os.path.normcase(os.path.realpath(os.path.abspath(chemin)))


def dossier_autorise(cfg: Config, dossier: str) -> bool:
    """Le dossier doit etre dossier_par_defaut, un dossier autorise, ou l'un de leurs sous-dossiers."""
    racines = [r for r in [cfg.dossier_par_defaut, *cfg.dossiers_autorises] if r]
    cible = _normaliser(dossier)
    for r in racines:
        racine = _normaliser(r)
        if cible == racine or cible.startswith(racine.rstrip(os.sep) + os.sep):
            return True
    return False


# ---------------------------------------------------------------------------
# Ecriture
# ---------------------------------------------------------------------------

_COMMENTAIRES = {
    "dossier_par_defaut": "Dossier ou Claude Code travaille quand le modele local ne precise pas 'dossier'.",
    "dossiers_autorises": "Autres dossiers (et sous-dossiers) ou Claude a le droit de travailler.",
    "mode_permission": 'plan = lecture seule | acceptEdits = peut modifier les fichiers | dontAsk = refuse '
                       'les outils non autorises (bypassPermissions est refuse)',
    "outils_autorises": 'Outils que Claude utilise sans demander (ex. "mcp__ghidra__*").',
    "max_etapes": "Nombre maximum d'etapes par tache (limite le cout).",
    "modele": 'Modele par defaut : "" = celui de Claude Code, sinon "haiku", "sonnet", "opus"...',
    "modeles_autorises": "Modeles que le modele local peut demander pour une tache.",
    "delai_attente": "Attente maxi de confier_a_claude (s). Le timeout OpenCode doit etre plus grand "
                     "(l'outil de configuration le calcule).",
    "delai_max_tache": "Duree maxi d'une tache (s) : au-dela, elle est arretee.",
    "chemin_claude": 'Chemin de claude.exe : "" = recherche automatique.',
    "dossier_donnees": 'Dossier des taches : "" = taches_claude a cote de l\'exe.',
}


def _toml(valeur) -> str:
    if isinstance(valeur, bool):
        return "true" if valeur else "false"
    if isinstance(valeur, int):
        return str(valeur)
    if isinstance(valeur, list):
        return "[" + ", ".join(_toml(v) for v in valeur) + "]"
    s = str(valeur)
    if "'" not in s and "\n" not in s:
        return f"'{s}'"  # chaine litterale : pas d'echappement des \ Windows
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def ecrire_config(cfg: Config, chemin: Path | None = None) -> Path:
    valider(cfg)
    chemin = chemin or chemin_config()
    lignes = ["# Reglages de Bridge-Open-Claude (ecrits par l'outil de configuration).",
              "# Les variables d'environnement PONT_* sont prioritaires sur ce fichier.", "", "[pont]"]
    for f in fields(Config):
        if f.name == "fichier_config":
            continue
        lignes += ["", f"# {_COMMENTAIRES[f.name]}", f"{f.name} = {_toml(getattr(cfg, f.name))}"]
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tmp = chemin.with_suffix(".tmp")
    tmp.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    os.replace(tmp, chemin)
    return chemin
