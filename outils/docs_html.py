# -*- coding: utf-8 -*-
"""Convertit les guides Markdown (docs\\*.md + CHANGELOG.md) en pages HTML autonomes,
livrees avec le setup (raccourcis du menu Demarrer).

Usage : python outils/docs_html.py <dossier de sortie>

Les ancres sont calculees comme sur GitHub (accents conserves) : les liens internes
fonctionnent a l'identique sur GitHub et dans les pages HTML.
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SOURCES = sorted((RACINE / "docs").glob("*.md")) + [RACINE / "CHANGELOG.md"]


def ancre_github(texte: str, separateur: str = "-") -> str:
    """Meme regle que GitHub : minuscules, ponctuation retiree, chaque espace -> tiret."""
    texte = re.sub(r"[^\w\- ]", "", texte.strip().lower())
    return texte.replace(" ", separateur)


def _liens_md_vers_html(texte: str) -> str:
    """[x](guide.md#ancre) -> [x](guide.html#ancre) pour les liens relatifs.
    Toutes les pages sont rangees dans le meme dossier : le prefixe docs/ (CHANGELOG) disparait."""
    def remplacer(m: re.Match) -> str:
        nom = m.group(1).removeprefix("docs/").removeprefix("../")
        return f"]({nom}.html{m.group(2) or ''})"
    return re.sub(r"\]\((?!https?:)([^)#\s]+)\.md(#[^)\s]*)?\)", remplacer, texte)


GABARIT = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titre} - Bridge-Open-Claude {version}</title>
<style>
  body {{ font: 15px/1.6 "Segoe UI", system-ui, sans-serif; color: #1f2328; max-width: 920px;
         margin: 0 auto; padding: 24px 32px 64px; }}
  h1, h2 {{ border-bottom: 1px solid #d0d7de; padding-bottom: .3em; }}
  h2 {{ margin-top: 2em; }}
  a {{ color: #0969da; }}
  code {{ font: 13px Consolas, monospace; background: #f3f4f6; padding: .1em .35em; border-radius: 4px; }}
  pre {{ background: #f6f8fa; padding: 12px 16px; border-radius: 6px; overflow-x: auto; }}
  pre code {{ background: none; padding: 0; }}
  table {{ border-collapse: collapse; margin: 1em 0; }}
  th, td {{ border: 1px solid #d0d7de; padding: 6px 12px; vertical-align: top; text-align: left; }}
  th {{ background: #f6f8fa; }}
  blockquote {{ margin: 1em 0; padding: 0 1em; color: #59636e; border-left: 4px solid #d0d7de; }}
  hr {{ border: 0; border-top: 1px solid #d0d7de; }}
  .pied {{ margin-top: 3em; font-size: 13px; color: #59636e; }}
</style>
</head>
<body>
{corps}
<p class="pied">Bridge-Open-Claude {version} &middot;
<a href="guide-utilisateur.html">Guide d'utilisation</a> &middot;
<a href="reglages.html">Réglages</a> &middot;
<a href="depannage.html">Dépannage</a> &middot;
<a href="CHANGELOG.html">Notes de version</a></p>
</body>
</html>
"""


def convertir(sortie: Path) -> list[Path]:
    import markdown

    sys.path.insert(0, str(RACINE))
    from pont_claude import __version__

    sortie.mkdir(parents=True, exist_ok=True)
    produits = []
    for source in SOURCES:
        texte = _liens_md_vers_html(source.read_text(encoding="utf-8"))
        titre = next((l[2:].strip() for l in texte.splitlines() if l.startswith("# ")), source.stem)
        corps = markdown.markdown(
            texte,
            extensions=["tables", "fenced_code", "sane_lists", "toc"],
            extension_configs={"toc": {"slugify": ancre_github}},
        )
        page = sortie / f"{source.stem}.html"
        page.write_text(GABARIT.format(titre=html.escape(titre), version=__version__, corps=corps),
                        encoding="utf-8")
        produits.append(page)
    return produits


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage : python outils/docs_html.py <dossier de sortie>")
    for p in convertir(Path(sys.argv[1])):
        print(p)
