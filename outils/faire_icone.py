# -*- coding: utf-8 -*-
"""Genere l'icone de l'application sans dependance externe (stdlib seule).

Dessine un motif "pont" (tablier + arches) sur un fond arrondi, puis ecrit
pont_claude/assets/app.ico (plusieurs tailles, images PNG encapsulees dans l'ICO,
format reconnu par Windows Vista et suivants).

Usage :
    python outils/faire_icone.py            # ecrit l'.ico
    python outils/faire_icone.py --apercu    # ecrit aussi un apercu PNG 256 px
"""

from __future__ import annotations

import math
import struct
import sys
import zlib
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DEST_ICO = RACINE / "pont_claude" / "assets" / "app.ico"
TAILLES = (16, 24, 32, 48, 64, 128, 256)
SURECH = 4  # super-echantillonnage pour lisser les bords

# Palette
FOND = (0x14, 0x2E, 0x4A)       # bleu nuit
FOND_BAS = (0x0E, 0x20, 0x36)   # bas du degrade
OR = (0xF0, 0xBE, 0x55)         # tablier et arches
OR_CLAIR = (0xFF, 0xD9, 0x87)   # reflets


def _melange(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _dans_coin_arrondi(x, y, r):
    """True si (x, y) dans [0,1]^2 en tenant compte d'un rayon de coin r."""
    cx = min(max(x, r), 1 - r)
    cy = min(max(y, r), 1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r ** 2


def _pixel(x, y):
    """Couleur RGBA (0..255) au point normalise (x, y) dans [0, 1]^2."""
    marge = 0.035
    r = 0.22
    # exterieur de la carte arrondie -> transparent
    nx = (x - marge) / (1 - 2 * marge)
    ny = (y - marge) / (1 - 2 * marge)
    if not (0 <= nx <= 1 and 0 <= ny <= 1) or not _dans_coin_arrondi(nx, ny, r):
        return (0, 0, 0, 0)

    # fond : degrade vertical
    coul = _melange(FOND, FOND_BAS, ny)

    def pose(c):
        nonlocal coul
        coul = c

    # --- geometrie du pont (en coords normalisees x, y) ---
    base = 0.74          # ligne d'appui des arches / bas des piles
    deck_y = 0.40        # centre du tablier
    deck_h = 0.055       # demi-hauteur du tablier
    piles = (0.16, 0.50, 0.84)
    arches = ((0.33, 0.185), (0.67, 0.185))  # (centre x, rayon)

    # arches (bande en demi-anneau sous le tablier)
    for cx, rr in arches:
        d = math.hypot(x - cx, y - base)
        if y <= base and (rr - 0.05) <= d <= rr:
            pose(OR)
    # piles verticales
    for px in piles:
        if abs(x - px) <= 0.028 and deck_y <= y <= base:
            pose(OR)
    # tablier (barre horizontale)
    if 0.10 <= x <= 0.90 and abs(y - deck_y) <= deck_h:
        pose(OR_CLAIR if y < deck_y else OR)
    # garde-corps (fin liseré au-dessus du tablier)
    if 0.10 <= x <= 0.90 and abs(y - (deck_y - deck_h - 0.03)) <= 0.012:
        pose(OR)
    # haubans (petits traits obliques du sommet vers le tablier)
    for px in (0.50,):
        for dx in (-0.22, -0.11, 0.11, 0.22):
            # droite reliant le sommet (px, deck_y-0.13) au tablier (px+dx, deck_y)
            x0, y0 = px, deck_y - 0.15
            x1, y1 = px + dx, deck_y - deck_h
            t = ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)
            if 0 <= t <= 1:
                px_, py_ = x0 + t * (x1 - x0), y0 + t * (y1 - y0)
                if math.hypot(x - px_, y - py_) <= 0.008:
                    pose(OR)
    # mat central
    if abs(x - 0.50) <= 0.016 and (deck_y - 0.17) <= y <= deck_y:
        pose(OR)

    return (coul[0], coul[1], coul[2], 255)


def _rendu(taille):
    """Retourne les octets RGBA (taille x taille), lisses par super-echantillonnage."""
    s = taille * SURECH
    gros = bytearray(s * s * 4)
    for j in range(s):
        y = (j + 0.5) / s
        for i in range(s):
            x = (i + 0.5) / s
            r, g, b, a = _pixel(x, y)
            o = (j * s + i) * 4
            gros[o], gros[o + 1], gros[o + 2], gros[o + 3] = r, g, b, a
    # reduction par moyenne de blocs SURECH x SURECH
    out = bytearray(taille * taille * 4)
    n = SURECH * SURECH
    for j in range(taille):
        for i in range(taille):
            sr = sg = sb = sa = 0
            for dj in range(SURECH):
                base = ((j * SURECH + dj) * s + i * SURECH) * 4
                for di in range(SURECH):
                    o = base + di * 4
                    a = gros[o + 3]
                    sr += gros[o] * a
                    sg += gros[o + 1] * a
                    sb += gros[o + 2] * a
                    sa += a
            o = (j * taille + i) * 4
            if sa:
                out[o], out[o + 1], out[o + 2] = sr // sa, sg // sa, sb // sa
            out[o + 3] = sa // n
    return bytes(out)


def _png(rgba, taille):
    """Encode un buffer RGBA en PNG (stdlib : zlib)."""
    lignes = bytearray()
    largeur_octets = taille * 4
    for j in range(taille):
        lignes.append(0)  # filtre "none"
        deb = j * largeur_octets
        lignes += rgba[deb:deb + largeur_octets]

    def bloc(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    entete = struct.pack(">IIBBBBB", taille, taille, 8, 6, 0, 0, 0)  # 8 bits, RGBA
    return (b"\x89PNG\r\n\x1a\n"
            + bloc(b"IHDR", entete)
            + bloc(b"IDAT", zlib.compress(bytes(lignes), 9))
            + bloc(b"IEND", b""))


def _ico(images):
    """Assemble un .ico a partir de (taille, octets_png)."""
    n = len(images)
    entete = struct.pack("<HHH", 0, 1, n)
    entrees = bytearray()
    donnees = bytearray()
    offset = 6 + n * 16
    for taille, png in images:
        dim = 0 if taille >= 256 else taille
        entrees += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png), offset)
        donnees += png
        offset += len(png)
    return bytes(entete + entrees + donnees)


def main(argv):
    DEST_ICO.parent.mkdir(parents=True, exist_ok=True)
    images = []
    for t in TAILLES:
        rgba = _rendu(t)
        images.append((t, _png(rgba, t)))
    DEST_ICO.write_bytes(_ico(images))
    print(f"OK : {DEST_ICO}  ({len(TAILLES)} tailles)")
    if "--apercu" in argv:
        ap = RACINE / "apercu-icone.png"
        gros = _rendu(256)
        ap.write_bytes(_png(gros, 256))
        print(f"Apercu : {ap}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
