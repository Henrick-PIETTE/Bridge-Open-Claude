# -*- coding: utf-8 -*-
import pytest

from pont_claude.config import Config, charger_config, dossier_autorise, ecrire_config


def test_defauts_sans_fichier(env_isole, monkeypatch):
    monkeypatch.delenv("PONT_DOSSIER")
    cfg = charger_config()
    assert cfg.mode_permission == "plan" and cfg.dossier_par_defaut == "" and cfg.fichier_config == ""


def test_aller_retour_toml(env_isole, tmp_path):
    cfg = Config(dossier_par_defaut=r"D:\Projet 'x'\a", dossiers_autorises=[r"C:\autre"],
                 mode_permission="acceptEdits", outils_autorises=["Read", "mcp__ghidra__*"],
                 modele="sonnet", delai_attente=120)
    chemin = ecrire_config(cfg, tmp_path / "b.toml")
    relu = charger_config(avec_env=False, chemin=chemin)
    for champ in ("dossier_par_defaut", "dossiers_autorises", "mode_permission", "outils_autorises",
                  "modele", "delai_attente"):
        assert getattr(relu, champ) == getattr(cfg, champ), champ


def test_env_prioritaire(env_isole, tmp_path, monkeypatch):
    ecrire_config(Config(mode_permission="acceptEdits", max_etapes=12), tmp_path / "bridge.toml")
    monkeypatch.setenv("PONT_MODE", "plan")
    cfg = charger_config()
    assert cfg.mode_permission == "plan" and cfg.max_etapes == 12
    assert charger_config(avec_env=False).mode_permission == "acceptEdits"


@pytest.mark.parametrize("mode", ["bypassPermissions", "nimportequoi"])
def test_modes_refuses(env_isole, monkeypatch, mode):
    monkeypatch.setenv("PONT_MODE", mode)
    with pytest.raises(ValueError):
        charger_config()


def test_default_devient_manual(env_isole, monkeypatch):
    monkeypatch.setenv("PONT_MODE", "default")
    assert charger_config().mode_permission == "manual"


def test_reglage_inconnu(env_isole, tmp_path):
    (tmp_path / "bridge.toml").write_text("[pont]\nfaute_de_frappe = 1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="inconnu"):
        charger_config()


def test_toml_invalide(env_isole, tmp_path):
    (tmp_path / "bridge.toml").write_text("[pont\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalide"):
        charger_config()


def test_dossiers_autorises(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    (a / "sous").mkdir(parents=True)
    b.mkdir()
    cfg = Config(dossier_par_defaut=str(a))
    assert dossier_autorise(cfg, str(a))
    assert dossier_autorise(cfg, str(a / "sous"))
    assert not dossier_autorise(cfg, str(b))
    assert not dossier_autorise(cfg, str(tmp_path / "a-voisin"))  # prefixe sans etre sous-dossier
    assert not dossier_autorise(cfg, str(a / ".." / "b"))
    cfg.dossiers_autorises = [str(b)]
    assert dossier_autorise(cfg, str(b))
