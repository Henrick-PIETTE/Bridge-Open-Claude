# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))


@pytest.fixture
def faux_claude(tmp_path) -> Path:
    """Un 'claude.cmd' qui appelle tests/faux_claude.py avec le Python courant."""
    cmd = tmp_path / "faux_claude.cmd"
    cmd.write_text(f'@"{sys.executable}" "{RACINE / "tests" / "faux_claude.py"}" %*\r\n', encoding="ascii")
    return cmd


@pytest.fixture
def env_isole(tmp_path, monkeypatch, faux_claude):
    """Environnement du pont isole : dossier de travail, donnees, config, faux claude."""
    travail = tmp_path / "travail"
    travail.mkdir()
    donnees = tmp_path / "donnees"
    for k in list(os.environ):
        if k.startswith("PONT_"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("PONT_CONFIG", str(tmp_path / "bridge.toml"))
    monkeypatch.setenv("PONT_DOSSIER", str(travail))
    monkeypatch.setenv("PONT_DONNEES", str(donnees))
    monkeypatch.setenv("PONT_CLAUDE", str(faux_claude))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    return {"travail": travail, "donnees": donnees, "tmp": tmp_path}
