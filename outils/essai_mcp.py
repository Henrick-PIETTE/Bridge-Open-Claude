# -*- coding: utf-8 -*-
"""
Essai de bout en bout du pont, par un vrai client MCP stdio (comme OpenCode).

  python outils/essai_mcp.py                    -> teste la version script, sans appeler Claude
  python outils/essai_mcp.py --reel             -> + vrais appels a Claude (modele haiku, quelques centimes)
  python outils/essai_mcp.py --exe dist\\bridge-open-claude\\bridge-open-claude.exe [--reel]
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
import time
from pathlib import Path

import anyio
from mcp.client.client import Client
from mcp.client.stdio import StdioServerParameters

RACINE = Path(__file__).resolve().parent.parent
echecs = 0


def verifier(nom: str, condition: bool, detail: str = "") -> None:
    global echecs
    print(f"  [{'OK' if condition else 'ECHEC'}] {nom}" + ("" if condition else f"\n        -> {detail[:500]}"))
    if not condition:
        echecs += 1


def texte(resultat) -> str:
    return "".join(getattr(c, "text", "") for c in resultat.content)


async def appeler(params, outil, args):
    async with Client(params) as client:
        return texte(await client.call_tool(outil, args))


async def principal(args) -> None:
    travail = Path(tempfile.mkdtemp(prefix="pont-essai-"))
    (travail / "note.txt").write_text("Le mot secret est : CAPYBARA.\n", encoding="utf-8")
    donnees = travail / "_taches"

    if args.exe:
        commande, arguments = str(Path(args.exe).resolve()), []
    else:
        commande, arguments = sys.executable, [str(RACINE / "bridge_open_claude.py")]

    def params(**env_sup):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"))}
        env.update({"PONT_DOSSIER": str(travail), "PONT_DONNEES": str(donnees), "PONT_MODELE": "haiku",
                    "PONT_MAX_ETAPES": "5", "PONT_MODE": "plan", **env_sup})
        return StdioServerParameters(command=commande, args=arguments, env=env, cwd=str(travail))

    print(f"Serveur : {commande} {' '.join(arguments)}\nDossier d'essai : {travail}\n")

    print("1. Demarrage et liste des outils")
    async with Client(params()) as client:
        noms = sorted(t.name for t in (await client.list_tools()).tools)
        verifier("6 outils exposes", noms == sorted(["confier_a_claude", "continuer_avec_claude",
                                                      "lancer_tache_claude", "etat_tache_claude",
                                                      "lister_taches_claude", "annuler_tache_claude"]), str(noms))

        print("2. Cas d'erreur (sans appeler Claude)")
        r = texte(await client.call_tool("etat_tache_claude", {"numero": "..\\..\\x"}))
        verifier("numero invalide refuse", "invalide" in r, r)
        r = texte(await client.call_tool("etat_tache_claude", {"numero": "20990101-000000-abcd"}))
        verifier("numero inconnu", "Aucune tache" in r, r)
        r = texte(await client.call_tool("lancer_tache_claude", {"tache": "x", "dossier": "Z:\\nexiste\\pas"}))
        verifier("dossier inexistant refuse", r.startswith("ECHEC") and "introuvable" in r, r)
        r = texte(await client.call_tool("confier_a_claude", {"tache": "   "}))
        verifier("consigne vide refusee", r.startswith("ECHEC"), r)

    r = await appeler(params(PONT_MODE="bypassPermissions"), "lister_taches_claude", {})
    verifier("bypassPermissions refuse par la config", "bypassPermissions" in r, r)

    if not args.reel:
        return

    print("3. Vrai appel : confier_a_claude (lecture d'un fichier du dossier)")
    t0 = time.time()
    r = await appeler(params(), "confier_a_claude",
                      {"tache": "Lis note.txt et reponds uniquement par le mot secret, en majuscules."})
    verifier("reponse correcte", "CAPYBARA" in r, r)
    m = re.search(r"session_id : ([0-9a-f-]{36})", r)
    verifier("session_id renvoye", bool(m), r)
    print(f"        ({time.time() - t0:.0f} s)")

    if m:
        print("4. Vrai appel : continuer_avec_claude (memoire de la conversation)")
        r = await appeler(params(), "continuer_avec_claude",
                          {"session_id": m.group(1), "message": "Repete le mot secret de tout a l'heure, a l'envers."})
        verifier("Claude se souvient", "ARABYPAC" in r.upper().replace(" ", ""), r)

    print("5. Delai d'attente depasse -> numero de tache, puis survie a la fermeture du pont")
    r = await appeler(params(PONT_DELAI_MAX="1"), "confier_a_claude",
                      {"tache": "Reponds uniquement par le mot : PONT-OK"})
    m = re.search(r"(\d{8}-\d{6}-[0-9a-f]{4})", r)
    verifier("numero renvoye au lieu d'une coupure", bool(m) and "continue" in r, r)
    # a ce stade le pont a ete ferme (fin du "async with") pendant que Claude travaillait
    if m:
        fin = time.time() + 180
        while True:
            r = await appeler(params(), "etat_tache_claude", {"numero": m.group(1)})
            if not r.startswith("EN COURS") or time.time() > fin:
                break
            await anyio.sleep(3)
        verifier("resultat recupere apres redemarrage du pont", "TERMINE" in r and "PONT-OK" in r, r)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--exe", help="chemin de bridge-open-claude.exe (sinon version script)")
    p.add_argument("--reel", action="store_true", help="faire de vrais appels a Claude")
    a = p.parse_args()
    anyio.run(principal, a)
    print(f"\n{'TOUT EST OK' if echecs == 0 else f'{echecs} ECHEC(S)'}")
    sys.exit(1 if echecs else 0)
