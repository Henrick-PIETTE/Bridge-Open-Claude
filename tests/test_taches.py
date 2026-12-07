# -*- coding: utf-8 -*-
"""Taches et outils MCP avec le faux claude (processus reels, lancement WMI compris)."""

import time

import anyio
import pytest
from mcp.client.client import Client

from pont_claude import serveur
from pont_claude.config import charger_config
from pont_claude.taches import EN_COURS, GestionnaireTaches


def attendre_fin(g, numero, delai=60):
    fin = time.time() + delai
    while time.time() < fin:
        info = g.etat(numero)
        if info["etat"] != EN_COURS:
            return info
        time.sleep(0.5)
    raise AssertionError("la tache ne s'est pas terminee")


@pytest.fixture
def g(env_isole):
    return GestionnaireTaches(charger_config())


def test_tache_simple_accents(g):
    info = attendre_fin(g, g.lancer("Analyse é à ç 漢字", modele="haiku"))
    assert info["ok"] and info["etat"] == "termine"
    assert "ECHO:Analyse é à ç 漢字" in info["reponse"] and "model=haiku" in info["reponse"]
    assert "mode=plan" in info["reponse"] and info["cout_usd"] == 0.0125
    assert info["lancement"] == "wmi"


def test_reprise_de_session(g):
    info = attendre_fin(g, g.lancer("suite", session_id="abc-123"))
    assert "resume=abc-123" in info["reponse"]


def test_plantage_et_erreur(g):
    p = attendre_fin(g, g.lancer("PLANTE"))
    assert p["etat"] == "echec" and "code 3" in p["reponse"] and "faux plantage" in p["reponse"]
    e = attendre_fin(g, g.lancer("ERREUR"))
    assert e["etat"] == "echec" and "error_during_execution" in e["reponse"]


def test_refus(g, env_isole, tmp_path):
    ailleurs = tmp_path / "ailleurs"
    ailleurs.mkdir()
    with pytest.raises(ValueError, match="non autorise"):
        g.lancer("x", dossier=str(ailleurs))
    with pytest.raises(ValueError, match="Modele 'gpt' non autorise"):
        g.lancer("x", modele="gpt")
    with pytest.raises(ValueError, match="vide"):
        g.lancer("   ")
    assert g.etat("..\\..\\x")["etat"] == "echec"


def test_annulation_lister_et_journal(g):
    longue = g.lancer("DORMIR")
    courte = g.lancer("rapide")
    attendre_fin(g, courte)
    assert g.etat(longue)["etat"] == EN_COURS
    assert g.annuler(longue)["etat"] == "arrete"
    assert g.etat(longue)["etat"] == "arrete"
    assert g.annuler(longue)["etat"] == "arrete"  # deja arretee : sans effet

    numeros = [t["numero"] for t in g.lister(10)]
    assert set(numeros) == {longue, courte}
    bilan = g.bilan_couts()
    assert bilan["taches"] == 2 and abs(bilan["total"] - 0.0125) < 1e-9  # l'annulee ne coute rien ici


def test_delai_max_tache(env_isole, monkeypatch):
    monkeypatch.setenv("PONT_DELAI_TACHE", "2")
    g = GestionnaireTaches(charger_config())
    n = g.lancer("DORMIR")
    time.sleep(3)
    assert g.etat(n)["etat"] == "arrete"


# --- outils MCP, serveur en memoire ------------------------------------------

def appeler(outil, args):
    async def f():
        async with Client(serveur.serveur) as c:
            r = await c.call_tool(outil, args)
            return "".join(getattr(x, "text", "") for x in r.content)
    return anyio.run(f)


@pytest.fixture
def outils(env_isole):
    serveur.reinitialiser()
    yield
    serveur.reinitialiser()


def test_outils_mcp(outils, monkeypatch):
    r = appeler("confier_a_claude", {"tache": "bonjour", "modele": "sonnet"})
    assert "ECHO:bonjour" in r and "model=sonnet" in r and "cout : 0.0125 USD" in r

    monkeypatch.setenv("PONT_DELAI_MAX", "1")
    serveur.reinitialiser()
    r = appeler("confier_a_claude", {"tache": "DORMIR"})
    assert "continue de travailler" in r
    numero = r.split("Tache numero : ")[1].split(".")[0]
    assert appeler("etat_tache_claude", {"numero": numero}).startswith("EN COURS")
    assert "annulee" in appeler("annuler_tache_claude", {"numero": numero})

    liste = appeler("lister_taches_claude", {})
    assert numero in liste and "Couts Claude" in liste


def test_outils_config_invalide(outils, monkeypatch):
    monkeypatch.setenv("PONT_MODE", "bypassPermissions")
    r = appeler("lister_taches_claude", {})
    assert r.startswith("ECHEC") and "bypassPermissions" in r
