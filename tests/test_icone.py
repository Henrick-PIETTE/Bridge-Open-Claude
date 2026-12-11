# -*- coding: utf-8 -*-
"""Icone de l'application : fichier valide, generation reproductible, references de build."""

import struct
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import faire_icone  # noqa: E402
from pont_claude import gui  # noqa: E402

ICO = RACINE / "pont_claude" / "assets" / "app.ico"


def _entetes_ico(octets: bytes):
    """Verifie l'en-tete ICO et renvoie la liste des tailles declarees."""
    reserve, type_, nb = struct.unpack_from("<HHH", octets, 0)
    assert reserve == 0 and type_ == 1 and nb > 0
    tailles = []
    for i in range(nb):
        largeur = octets[6 + i * 16]
        tailles.append(largeur or 256)  # 0 signifie 256
    return tailles


def test_ico_present_et_valide():
    assert ICO.exists(), "app.ico manquant : lancer python outils/faire_icone.py"
    tailles = _entetes_ico(ICO.read_bytes())
    assert len(tailles) == len(faire_icone.TAILLES)
    assert set(tailles) == set(faire_icone.TAILLES)


def test_generation_reproductible(tmp_path, monkeypatch):
    dest = tmp_path / "app.ico"
    monkeypatch.setattr(faire_icone, "DEST_ICO", dest)
    faire_icone.main([])
    assert dest.read_bytes() == ICO.read_bytes(), \
        "app.ico du depot different de la generation : relancer faire_icone.py et committer"


def test_gui_trouve_l_icone():
    assert gui.chemin_icone() == ICO


def test_build_reference_l_icone():
    spec = (RACINE / "bridge-open-claude.spec").read_text(encoding="utf-8")
    assert "app.ico" in spec and "icon=icone" in spec
    iss = (RACINE / "installer.iss").read_text(encoding="utf-8-sig")
    assert "SetupIconFile" in iss and "app.ico" in iss


def test_infobulles_non_vides():
    assert gui.INFOBULLES
    for cle, texte in gui.INFOBULLES.items():
        assert texte.strip(), f"infobulle vide : {cle}"
