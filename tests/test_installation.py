# -*- coding: utf-8 -*-
from pathlib import Path

from pont_claude import agents_md, installation, opencode_config
from pont_claude.config import Config, charger_config

RACINE = Path(__file__).resolve().parent.parent


def test_agents_md_ajout_mise_a_jour_retrait(tmp_path):
    f = tmp_path / "AGENTS.md"
    f.write_text("# Mes regles\n\nNe touche pas a ceci.\n", encoding="utf-8")
    assert agents_md.ajouter_regles(tmp_path)["action"] == "ajoute"
    assert agents_md.ajouter_regles(tmp_path)["action"] == "mis a jour"
    texte = f.read_text(encoding="utf-8")
    assert texte.count(agents_md.DEBUT) == 1 and "Ne touche pas a ceci." in texte
    agents_md.retirer_regles(tmp_path)
    assert f.read_text(encoding="utf-8") == "# Mes regles\n\nNe touche pas a ceci.\n"


def test_agents_md_seul_bloc_supprime_le_fichier(tmp_path):
    agents_md.ajouter_regles(tmp_path)
    r = agents_md.retirer_regles(tmp_path)
    assert r["retire"] and r.get("supprime") and not (tmp_path / "AGENTS.md").exists()


def test_agents_md_du_depot_a_jour():
    """Le AGENTS.md livre dans le depot doit etre identique aux regles installees."""
    assert (RACINE / "AGENTS.md").read_text(encoding="utf-8").strip() == agents_md.REGLES.strip()


def test_installer_puis_desinstaller(env_isole):
    projet = env_isole["tmp"] / "projet"
    projet.mkdir()
    cfg = Config(dossier_par_defaut=str(env_isole["travail"]), delai_attente=300)
    lignes = installation.installer(cfg, None, [str(projet)])
    assert any("ajoute" in l for l in lignes), lignes

    f = opencode_config.fichier_config_globale()
    assert opencode_config.entree_actuelle(f)["timeout"]["execution"] == 360000
    assert agents_md.regles_presentes(projet)
    assert charger_config(avec_env=False).delai_attente == 300
    etat = installation.lire_etat()
    assert str(f) in etat["configs_opencode"] and str(projet) in etat["projets_agents"]

    installation.desinstaller(supprimer_donnees=False)
    assert opencode_config.entree_actuelle(f) is None
    assert not agents_md.regles_presentes(projet)
    assert Path(charger_config(avec_env=False).fichier_config).exists()  # reglages gardes


def test_installer_refuse_un_opencode_json_invalide(env_isole):
    f = opencode_config.fichier_config_globale()
    f.parent.mkdir(parents=True)
    f.write_text("{ invalide", encoding="utf-8")
    try:
        installation.installer(Config(dossier_par_defaut=str(env_isole["travail"])))
        assert False, "aurait du echouer"
    except opencode_config.ErreurConfigOpenCode:
        pass
    assert not (env_isole["tmp"] / "bridge.toml").exists()  # rien d'ecrit


def test_desinstaller_sans_installation(env_isole):
    assert installation.desinstaller() == ["Rien a retirer : le pont n'etait declare nulle part."]


class _FauxProc:
    def __init__(self, returncode, sortie=""):
        self.returncode = returncode
        self.stdout = sortie
        self.stderr = ""


def test_nettoyer_claude_code_retire(monkeypatch):
    import pont_claude.taches as taches
    monkeypatch.setattr(taches, "localiser_claude", lambda chemin="": "claude")
    appels = []

    def faux_run(cmd, **k):
        appels.append(cmd)
        if "user" in cmd:
            return _FauxProc(0, "Removed MCP server bridge-open-claude")
        return _FauxProc(1, "No MCP server found")

    monkeypatch.setattr(installation.subprocess, "run", faux_run)
    lignes = installation.nettoyer_claude_code()
    assert any("retire (portee user)" in l for l in lignes)
    assert all(cmd[:4] == ["claude", "mcp", "remove", "bridge-open-claude"] for cmd in appels)


def test_nettoyer_claude_code_rien(monkeypatch):
    import pont_claude.taches as taches
    monkeypatch.setattr(taches, "localiser_claude", lambda chemin="": "claude")
    monkeypatch.setattr(installation.subprocess, "run",
                        lambda *a, **k: _FauxProc(1, "No MCP server found"))
    assert installation.nettoyer_claude_code() == [
        "Claude Code : aucun serveur 'bridge-open-claude' declare (rien a retirer)."]


def test_nettoyer_claude_code_sans_claude(monkeypatch):
    import pont_claude.taches as taches
    monkeypatch.setattr(taches, "localiser_claude", lambda chemin="": None)
    assert "introuvable" in installation.nettoyer_claude_code()[0]


def test_nettoyer_tout(env_isole, monkeypatch):
    import pont_claude.taches as taches
    installation.installer(Config(dossier_par_defaut=str(env_isole["travail"])))
    monkeypatch.setattr(taches, "localiser_claude", lambda chemin="": None)  # on saute Claude Code
    lignes = installation.nettoyer_tout()
    assert any("Nettoyage complet" in l for l in lignes)
    assert opencode_config.entree_actuelle(opencode_config.fichier_config_globale()) is None


def test_cli_nettoyer_tout(monkeypatch):
    from pont_claude import cli
    appel = []
    monkeypatch.setattr(installation, "nettoyer_tout", lambda: appel.append(True) or ["fait"])
    assert cli.main(["--nettoyer-tout"]) == 0
    assert appel
