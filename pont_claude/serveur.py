# -*- coding: utf-8 -*-
"""
Serveur MCP (stdio) lance par OpenCode. Outils exposes au modele local :

  - confier_a_claude      : confie une tache a Claude Code et attend la reponse
  - continuer_avec_claude : message de suite dans une conversation Claude existante
  - lancer_tache_claude   : lance une tache longue sans attendre
  - etat_tache_claude     : etat / resultat d'une tache
  - lister_taches_claude  : taches recentes + couts cumules
  - annuler_tache_claude  : arrete une tache en cours
"""

from __future__ import annotations

import logging
import sys
import time

import anyio
from mcp.server.mcpserver import MCPServer

from . import __version__
from .config import charger_config
from .taches import EN_COURS, GestionnaireTaches, preparer_processus_enfants

log = logging.getLogger("bridge-open-claude")

_etat: dict = {}


def gestionnaire() -> GestionnaireTaches:
    """Charge la config au premier appel. En cas d'erreur, leve ValueError avec un message lisible
    (le serveur reste demarre : le modele local voit l'erreur au lieu d'un serveur muet)."""
    if "g" not in _etat:
        try:
            _etat["g"] = GestionnaireTaches(charger_config())
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"configuration du pont invalide : {e}") from None
    return _etat["g"]


def reinitialiser() -> None:
    """Oublie la config chargee (tests)."""
    _etat.clear()


serveur = MCPServer(
    "bridge-open-claude",
    version=__version__,
    instructions=(
        "Delegue les taches lourdes a Claude Code. Claude ne voit pas ta conversation : "
        "ta consigne doit etre complete (objectif, fichiers, format de reponse attendu)."
    ),
)


# ---------------------------------------------------------------------------
# Mise en forme pour le modele local
# ---------------------------------------------------------------------------

def _formater(info: dict) -> str:
    etat = info.get("etat")
    numero = info.get("numero", "?")
    if etat == EN_COURS:
        minutes = (time.time() - info.get("debut_ts", time.time())) / 60
        return (f"EN COURS : Claude travaille encore sur la tache {numero} "
                f"(depuis {minutes:.0f} min). Redemande plus tard avec etat_tache_claude(\"{numero}\").")

    texte = info.get("reponse", "")
    if not info.get("ok"):
        texte = "ECHEC : " + texte
    details = []
    if info.get("session_id"):
        details.append(f"session_id : {info['session_id']} (pour continuer_avec_claude)")
    if info.get("cout_usd") is not None:
        details.append(f"cout : {info['cout_usd']:.4f} USD")
    if info.get("duree_s") is not None:
        details.append(f"duree : {info['duree_s']} s")
    if details:
        texte += "\n\n[" + " | ".join(details) + "]"
    return texte


async def _lancer_et_attendre(consigne: str, dossier: str, session_id: str | None, modele: str) -> str:
    try:
        g = gestionnaire()
        numero = g.lancer(consigne, dossier, session_id, modele)
    except (ValueError, RuntimeError, OSError) as e:
        return f"ECHEC : {e}"

    fin = time.monotonic() + g.cfg.delai_attente
    while True:
        info = g.etat(numero)
        if info["etat"] != EN_COURS:
            return _formater(info)
        if time.monotonic() >= fin:
            # On ne tue PAS Claude : la tache continue, on rend la main avec son numero.
            return (f"Claude n'a pas fini dans le delai d'attente ({g.cfg.delai_attente} s), "
                    f"mais il continue de travailler. Tache numero : {numero}. "
                    f"Recupere le resultat plus tard avec etat_tache_claude(\"{numero}\").")
        await anyio.sleep(1)


# ---------------------------------------------------------------------------
# Outils MCP
# ---------------------------------------------------------------------------

@serveur.tool()
async def confier_a_claude(tache: str, dossier: str = "", modele: str = "") -> str:
    """
    Confie une tache LOURDE a Claude Code (modele puissant, payant) et attend la reponse.
    A utiliser pour : analyse de gros code, decompilation Ghidra complexe, refactoring,
    debogage difficile, architecture. Decris la tache de facon complete et autonome
    (Claude ne voit pas ta conversation) : objectif, fichiers concernes, format de reponse.
    'dossier' = dossier de travail (vide = dossier du projet par defaut).
    'modele' = facultatif : "haiku" (simple, peu cher), "sonnet", "opus" (tres difficile).
    Si Claude met trop longtemps, tu recois un numero de tache a suivre avec etat_tache_claude.
    """
    return await _lancer_et_attendre(tache, dossier, None, modele)


@serveur.tool()
async def continuer_avec_claude(session_id: str, message: str, dossier: str = "", modele: str = "") -> str:
    """
    Envoie un message de suite dans une conversation Claude Code deja commencee
    (Claude se souvient de ce qu'il a fait). session_id = celui renvoye precedemment.
    Utilise le meme 'dossier' que pour la premiere tache.
    """
    if not session_id.strip():
        return "ECHEC : session_id vide."
    return await _lancer_et_attendre(message, dossier, session_id.strip(), modele)


@serveur.tool()
def lancer_tache_claude(tache: str, dossier: str = "", modele: str = "") -> str:
    """
    Lance une tache TRES LONGUE chez Claude Code en arriere-plan et rend la main tout de suite.
    Renvoie un numero de tache. Verifie ensuite avec etat_tache_claude(numero).
    La tache continue meme si OpenCode est ferme.
    """
    try:
        numero = gestionnaire().lancer(tache, dossier, None, modele)
    except (ValueError, RuntimeError, OSError) as e:
        return f"ECHEC : {e}"
    return f"Tache lancee. Numero : {numero}. Demande l'avancement avec etat_tache_claude(\"{numero}\")."


@serveur.tool()
def etat_tache_claude(numero: str) -> str:
    """Donne l'etat d'une tache lancee avec lancer_tache_claude (en cours / termine + resultat)."""
    try:
        info = gestionnaire().etat(numero)
    except ValueError as e:
        return f"ECHEC : {e}"
    if info["etat"] == EN_COURS:
        return _formater(info)
    return f"TACHE {info.get('numero', numero)} : {info['etat'].upper()}.\n\n" + _formater(info)


@serveur.tool()
def lister_taches_claude(nombre: int = 10) -> str:
    """Liste les taches Claude les plus recentes (etat, cout, debut de la consigne) et les couts cumules."""
    try:
        g = gestionnaire()
        taches = g.lister(min(max(nombre, 1), 50))
        bilan = g.bilan_couts()
    except ValueError as e:
        return f"ECHEC : {e}"
    lignes = []
    for t in taches:
        cout = f"{t['cout_usd']:.4f} USD" if t.get("cout_usd") is not None else "-"
        consigne = " ".join((t.get("tache") or "").split())[:80]
        lignes.append(f"- {t.get('numero')} | {t.get('etat')} | {cout} | {consigne}")
    entete = (f"Couts Claude : aujourd'hui {bilan['aujourdhui']:.4f} USD | 30 jours {bilan['30_jours']:.4f} USD "
              f"| total {bilan['total']:.4f} USD ({bilan['taches']} taches terminees)")
    return entete + "\n\n" + ("\n".join(lignes) if lignes else "Aucune tache.")


@serveur.tool()
def annuler_tache_claude(numero: str) -> str:
    """Arrete une tache Claude en cours (lancee par erreur ou devenue inutile)."""
    try:
        info = gestionnaire().annuler(numero)
    except ValueError as e:
        return f"ECHEC : {e}"
    if info.get("etat") == "arrete" and info.get("reponse") == "Tache annulee a la demande.":
        return f"Tache {info['numero']} annulee."
    return f"Rien a annuler : la tache {info.get('numero', numero)} est '{info.get('etat')}'. " + \
        (info.get("reponse") or "")[:300]


# ---------------------------------------------------------------------------

def main() -> None:
    # Rien ne doit etre ecrit sur stdout (canal MCP) : les journaux vont sur stderr.
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING,
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    try:
        gestionnaire()
    except ValueError as e:
        log.error(str(e))
    preparer_processus_enfants()
    serveur.run("stdio")
