# -*- coding: utf-8 -*-
"""Documentation : liens relatifs et ancres valides (sur GitHub comme dans les pages HTML du setup)."""

import re
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

from docs_html import ancre_github  # noqa: E402

DOCS = [RACINE / "README.md", RACINE / "CHANGELOG.md", *sorted((RACINE / "docs").glob("*.md"))]
LIEN = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def _sans_code(texte: str) -> str:
    return re.sub(r"```.*?```", "", texte, flags=re.S)


def _ancres(fichier: Path) -> set[str]:
    titres = re.findall(r"^#{1,6} (.+)$", _sans_code(fichier.read_text(encoding="utf-8")), flags=re.M)
    return {ancre_github(t) for t in titres}


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: p.name)
def test_liens_internes(doc):
    erreurs = []
    for cible in LIEN.findall(_sans_code(doc.read_text(encoding="utf-8"))):
        if re.match(r"(https?|mailto):", cible):
            continue
        chemin, _, ancre = cible.partition("#")
        fichier = (doc.parent / chemin).resolve() if chemin else doc
        if not fichier.exists():
            erreurs.append(f"fichier absent : {cible}")
        elif ancre and fichier.suffix == ".md" and ancre not in _ancres(fichier):
            erreurs.append(f"ancre absente : {cible}")
    assert not erreurs, "\n".join(erreurs)


def test_guide_contient_exemples_de_prompts():
    texte = (RACINE / "docs" / "guide-utilisateur.md").read_text(encoding="utf-8")
    assert "### Exemples de prompts" in texte
    assert "Refactoring sur plusieurs fichiers" in texte  # dev general
    assert "Ghidra" in texte and "x64dbg" in texte          # retro-ingenierie
    assert "Cadre d'utilisation" in texte                   # note de cadre legitime


def test_bouton_guide_trouve_le_fichier():
    from pont_claude import gui
    guide = gui.chemin_guide()
    assert guide is not None and guide.name == "guide-utilisateur.md"
    assert gui.INFOBULLES.get("guide")


def test_conversion_html(tmp_path):
    pytest.importorskip("markdown")
    from docs_html import convertir
    pages = convertir(tmp_path)
    assert {p.name for p in pages} >= {"guide-utilisateur.html", "depannage.html", "reglages.html", "CHANGELOG.html"}
    texte = (tmp_path / "guide-utilisateur.html").read_text(encoding="utf-8")
    assert 'href="depannage.html#' in texte
    assert not [h for h in re.findall(r'href="([^"]+)"', texte) if re.search(r"\.md(#|$)", h)]
