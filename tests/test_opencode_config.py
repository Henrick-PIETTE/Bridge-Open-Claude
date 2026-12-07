# -*- coding: utf-8 -*-
import json

import pytest

from pont_claude import opencode_config as oc

CMD = [r"C:\Pont\bridge-open-claude.exe"]


def lire(f):
    return json.loads(f.read_text(encoding="utf-8"))


def test_fichier_neuf_format_v2(tmp_path):
    f = tmp_path / "opencode.json"
    r = oc.ajouter_pont(f, CMD, 900, (2, 4, 5))
    e = lire(f)["mcp"]["servers"][oc.NOM_SERVEUR]
    assert r["format"] == "2.x" and r["sauvegarde"] is None
    assert e["command"] == CMD and e["codemode"] is False and e["timeout"]["execution"] == 960000


def test_ancien_format_conserve_et_autres_serveurs_intacts(tmp_path):
    f = tmp_path / "opencode.json"
    origine = {"model": "ollama/x", "mcp": {"ghidra": {"type": "local", "command": ["uvx"], "enabled": True}}}
    f.write_text(json.dumps(origine), encoding="utf-8")
    r = oc.ajouter_pont(f, CMD, 600, (2, 4, 5))
    d = lire(f)
    assert r["format"] == "ancien" and r["sauvegarde"]
    assert d["model"] == "ollama/x" and d["mcp"]["ghidra"] == origine["mcp"]["ghidra"]
    assert d["mcp"][oc.NOM_SERVEUR]["timeout"] == 660000 and d["mcp"][oc.NOM_SERVEUR]["codemode"] is False
    assert json.loads(open(r["sauvegarde"], encoding="utf-8").read()) == origine


def test_opencode_1x_sans_codemode(tmp_path):
    f = tmp_path / "opencode.json"
    oc.ajouter_pont(f, CMD, 900, (1, 9, 0))
    e = lire(f)["mcp"][oc.NOM_SERVEUR]
    assert "codemode" not in e and e["timeout"] == 960000


def test_mise_a_jour_garde_les_ajouts_utilisateur(tmp_path):
    f = tmp_path / "opencode.json"
    oc.ajouter_pont(f, CMD, 900, (2, 4, 5))
    d = lire(f)
    d["mcp"]["servers"][oc.NOM_SERVEUR]["environment"] = {"PONT_MODE": "plan"}
    f.write_text(json.dumps(d), encoding="utf-8")
    r = oc.ajouter_pont(f, [r"D:\nouveau\bridge-open-claude.exe"], 300, (2, 4, 5))
    e = lire(f)["mcp"]["servers"][oc.NOM_SERVEUR]
    assert r["mise_a_jour"] and e["environment"] == {"PONT_MODE": "plan"}
    assert e["command"] == [r"D:\nouveau\bridge-open-claude.exe"] and e["timeout"]["execution"] == 360000


def test_jsonc_commentaires_et_virgules(tmp_path):
    f = tmp_path / "opencode.jsonc"
    f.write_text('{\n  // modele\n  "model": "a//b", /* bloc */\n  "mcp": {},\n}\n', encoding="utf-8")
    r = oc.ajouter_pont(f, CMD, 900, (2, 4, 5))
    d = lire(f)
    assert d["model"] == "a//b" and r["commentaires_perdus"]


def test_fichier_invalide_indique_la_ligne_et_ne_touche_rien(tmp_path):
    f = tmp_path / "opencode.json"
    casse = '{\n  "provider": {}\n},\n  "mcp": {}\n}\n'  # accolade en trop (cas reel)
    f.write_text(casse, encoding="utf-8")
    with pytest.raises(oc.ErreurConfigOpenCode, match="ligne 3"):
        oc.ajouter_pont(f, CMD, 900, (2, 4, 5))
    assert f.read_text(encoding="utf-8") == casse
    assert not list(tmp_path.glob("*.bak-*"))


def test_retrait(tmp_path):
    f = tmp_path / "opencode.json"
    f.write_text(json.dumps({"mcp": {"ghidra": {"type": "local", "command": ["x"]}}}), encoding="utf-8")
    oc.ajouter_pont(f, CMD, 900, (2, 4, 5))
    assert oc.entree_actuelle(f) is not None
    r = oc.retirer_pont(f)
    assert r["retire"] and oc.entree_actuelle(f) is None and "ghidra" in lire(f)["mcp"]
    assert oc.retirer_pont(f)["retire"] is False


def test_fichier_global_suit_xdg(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert oc.fichier_config_globale() == tmp_path / "opencode" / "opencode.json"
    (tmp_path / "opencode").mkdir()
    (tmp_path / "opencode" / "opencode.jsonc").write_text("{}", encoding="utf-8")
    assert oc.fichier_config_globale().name == "opencode.jsonc"
