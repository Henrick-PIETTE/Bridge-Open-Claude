# -*- coding: utf-8 -*-
"""
Fenetre de configuration de Bridge-Open-Claude (Tkinter).

Enregistrer = ecrire bridge.toml + declarer le pont dans OpenCode (+ regles AGENTS.md).
Les traitements lents (diagnostic) tournent dans un fil a part ; l'interface est mise a jour
par une file d'attente lue avec after() (Tkinter n'est pas utilisable depuis un autre fil).
"""

from __future__ import annotations

import os
import queue
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import __version__, opencode_config
from .config import OUTILS_STANDARD, Config, charger_config, chemin_config
from .installation import desinstaller, installer, lire_etat

MODES = [
    ("plan", "plan : analyse et propose, ne modifie rien (le plus sûr)"),
    ("acceptEdits", "acceptEdits : peut modifier les fichiers du projet"),
    ("dontAsk", "dontAsk : refuse tout outil non autorisé, sans bloquer"),
    ("auto", "auto : Claude décide seul des permissions"),
    ("manual", "manual : demande la permission (bloque en arrière-plan, déconseillé)"),
]
MODELE_DEFAUT = "(défaut de Claude Code)"

# Aides affichees au survol (vouvoiement : destinees a l'utilisateur humain).
INFOBULLES = {
    "dossier": "Dossier où Claude Code travaille quand la tâche ne précise pas de dossier. "
               "Choisissez un dossier existant.",
    "dossiers_permis": "Dossiers supplémentaires (et leurs sous-dossiers) où Claude a le droit "
                       "d'intervenir, en plus du dossier de travail.",
    "mode": "Niveau d'autonomie de Claude. « plan » n'écrit rien (le plus sûr) ; « acceptEdits » "
            "autorise les modifications de fichiers.",
    "modele": "Modèle utilisé quand la tâche n'en demande pas. "
              "« (défaut) » laisse Claude Code choisir.",
    "etapes": "Nombre maximum d'étapes par tâche. Limite le coût et la durée.",
    "delai": "Temps maximum d'attente d'une réponse. Au-delà, l'outil renvoie un numéro de tâche "
             "et Claude continue en arrière-plan.",
    "outils": "Outils que Claude peut utiliser sans demander. Read/Grep/Glob lisent ; "
              "Edit/Write modifient les fichiers.",
    "outils_autres": "Outils supplémentaires autorisés, séparés par des virgules "
                     "(ex. mcp__ghidra__* si Ghidra est branché sur Claude Code).",
    "oc_global": "Déclare le pont pour tous vos projets OpenCode.",
    "oc_projet": "Déclare le pont uniquement dans le dossier de projet choisi.",
    "agents": "Ajoute au fichier AGENTS.md du projet les règles qui indiquent au modèle local "
              "quand déléguer une tâche lourde à Claude.",
    "guide": "Ouvre le guide d'utilisation : installation, réglages et exemples de prompts.",
    "enregistrer": "Écrit les réglages (bridge.toml) et déclare le pont dans OpenCode.",
    "tester": "Vérifie l'installation (Claude Code, OpenCode, déclaration du pont).",
    "reel": "Lance un vrai appel facturé à Claude pour vérifier la chaîne de bout en bout.",
    "desinstaller": "Retire le pont de la configuration d'OpenCode et des fichiers AGENTS.md.",
}


def chemin_icone() -> Path | None:
    """Emplacement de app.ico, que l'application soit compilee (onedir) ou non."""
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        p = base / "assets" / "app.ico"
    else:
        p = Path(__file__).resolve().parent / "assets" / "app.ico"
    return p if p.exists() else None


def chemin_guide() -> Path | None:
    """Guide d'utilisation : le HTML livre a cote de l'exe (compile), sinon le .md du depot."""
    if getattr(sys, "frozen", False):
        html = Path(sys.executable).parent / "docs" / "guide-utilisateur.html"
        return html if html.exists() else None
    md = Path(__file__).resolve().parent.parent / "docs" / "guide-utilisateur.md"
    return md if md.exists() else None


class Infobulle:
    """Petite fenetre d'aide affichee au survol d'un widget (apres un court delai)."""

    def __init__(self, widget: tk.Widget, texte: str, delai: int = 500):
        self.widget = widget
        self.texte = texte
        self.delai = delai
        self._apres: str | None = None
        self._haut: tk.Toplevel | None = None
        widget.bind("<Enter>", self._entrer, add="+")
        widget.bind("<Leave>", self._sortir, add="+")
        widget.bind("<ButtonPress>", self._sortir, add="+")

    def _entrer(self, _=None) -> None:
        self._annuler()
        self._apres = self.widget.after(self.delai, self._montrer)

    def _montrer(self) -> None:
        if self._haut or not self.texte:
            return
        x = self.widget.winfo_rootx() + 14
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self._haut = tk.Toplevel(self.widget)
        self._haut.wm_overrideredirect(True)
        self._haut.wm_geometry(f"+{x}+{y}")
        tk.Label(self._haut, text=self.texte, justify="left", background="#ffffe0",
                 relief="solid", borderwidth=1, wraplength=320, padx=6, pady=4,
                 font=("Segoe UI", 9)).pack()

    def _sortir(self, _=None) -> None:
        self._annuler()
        if self._haut is not None:
            self._haut.destroy()
            self._haut = None

    def _annuler(self) -> None:
        if self._apres is not None:
            self.widget.after_cancel(self._apres)
            self._apres = None


class Fenetre:
    def __init__(self, racine: tk.Tk):
        self.r = racine
        self.file: queue.Queue = queue.Queue()
        racine.title(f"Bridge-Open-Claude {__version__} - configuration")
        racine.minsize(760, 640)
        icone = chemin_icone()
        if icone is not None:
            try:
                racine.iconbitmap(default=str(icone))
            except tk.TclError:
                pass

        try:
            self.cfg = charger_config(avec_env=False)
            erreur_cfg = ""
        except ValueError as e:
            self.cfg, erreur_cfg = Config(), str(e)

        self._construire()
        self._remplir()
        if erreur_cfg:
            self.journal(f"bridge.toml illisible, valeurs par defaut chargees : {erreur_cfg}")
        self.journal(f"Réglages : {chemin_config()}")
        self.r.after(100, self._lire_file)
        self.tester(rapide=True)

    # ------------------------------------------------------------------ interface

    @staticmethod
    def _info(widget: tk.Widget, cle: str) -> None:
        """Attache l'infobulle INFOBULLES[cle] au widget."""
        Infobulle(widget, INFOBULLES[cle])

    def _construire(self) -> None:
        p = {"padx": 8, "pady": 4}
        cadre = ttk.Frame(self.r, padding=10)
        cadre.pack(fill="both", expand=True)
        cadre.columnconfigure(0, weight=1)

        # --- Etat
        etat = ttk.LabelFrame(cadre, text="État", padding=6)
        etat.grid(row=0, column=0, sticky="ew", **p)
        self.voyants: dict[str, ttk.Label] = {}
        for i, nom in enumerate(["Claude Code", "OpenCode", "Pont dans OpenCode"]):
            ttk.Label(etat, text=nom + " :").grid(row=0, column=2 * i, sticky="w", padx=(0, 4))
            v = ttk.Label(etat, text="...", width=22)
            v.grid(row=0, column=2 * i + 1, sticky="w", padx=(0, 16))
            self.voyants[nom] = v

        # --- Reglages Claude
        rg = ttk.LabelFrame(cadre, text="Claude Code", padding=6)
        rg.grid(row=1, column=0, sticky="ew", **p)
        rg.columnconfigure(1, weight=1)

        lab_dossier = ttk.Label(rg, text="Dossier de travail :")
        lab_dossier.grid(row=0, column=0, sticky="w")
        self.v_dossier = tk.StringVar()
        e_dossier = ttk.Entry(rg, textvariable=self.v_dossier)
        e_dossier.grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Button(rg, text="Parcourir...", command=lambda: self._choisir(self.v_dossier)).grid(row=0, column=2)
        self._info(lab_dossier, "dossier")
        self._info(e_dossier, "dossier")

        lab_dossiers = ttk.Label(rg, text="Autres dossiers permis :")
        lab_dossiers.grid(row=1, column=0, sticky="nw", pady=(4, 0))
        self.l_dossiers = tk.Listbox(rg, height=3)
        self.l_dossiers.grid(row=1, column=1, sticky="ew", padx=4, pady=(4, 0))
        self._info(lab_dossiers, "dossiers_permis")
        self._info(self.l_dossiers, "dossiers_permis")
        bd = ttk.Frame(rg)
        bd.grid(row=1, column=2, sticky="n", pady=(4, 0))
        ttk.Button(bd, text="Ajouter...", command=self._ajouter_dossier).pack(fill="x")
        ttk.Button(bd, text="Retirer", command=self._retirer_dossier).pack(fill="x", pady=(2, 0))

        lab_mode = ttk.Label(rg, text="Mode :")
        lab_mode.grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.v_mode = tk.StringVar()
        cb_mode = ttk.Combobox(rg, textvariable=self.v_mode, state="readonly", values=[m[1] for m in MODES])
        cb_mode.grid(row=2, column=1, columnspan=2, sticky="ew", padx=4, pady=(6, 0))
        self._info(lab_mode, "mode")
        self._info(cb_mode, "mode")

        ligne = ttk.Frame(rg)
        ligne.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        lab_modele = ttk.Label(ligne, text="Modèle par défaut :")
        lab_modele.pack(side="left")
        self.v_modele = tk.StringVar()
        cb_modele = ttk.Combobox(ligne, textvariable=self.v_modele, width=24,
                                 values=[MODELE_DEFAUT, "haiku", "sonnet", "opus"])
        cb_modele.pack(side="left", padx=(4, 16))
        lab_etapes = ttk.Label(ligne, text="Étapes max :")
        lab_etapes.pack(side="left")
        self.v_etapes = tk.IntVar()
        sp_etapes = ttk.Spinbox(ligne, from_=1, to=500, textvariable=self.v_etapes, width=6)
        sp_etapes.pack(side="left", padx=(4, 16))
        lab_delai = ttk.Label(ligne, text="Attente max (s) :")
        lab_delai.pack(side="left")
        self.v_delai = tk.IntVar()
        sp_delai = ttk.Spinbox(ligne, from_=30, to=3600, increment=30, textvariable=self.v_delai, width=6,
                               command=self._maj_timeout)
        sp_delai.pack(side="left", padx=4)
        self._info(lab_modele, "modele")
        self._info(cb_modele, "modele")
        self._info(lab_etapes, "etapes")
        self._info(sp_etapes, "etapes")
        self._info(lab_delai, "delai")
        self._info(sp_delai, "delai")
        self.l_timeout = ttk.Label(ligne, text="", foreground="gray")
        self.l_timeout.pack(side="left", padx=4)
        self.v_delai.trace_add("write", lambda *_: self._maj_timeout())

        lab_outils = ttk.Label(rg, text="Outils autorisés :")
        lab_outils.grid(row=4, column=0, sticky="nw", pady=(6, 0))
        outils = ttk.Frame(rg)
        outils.grid(row=4, column=1, columnspan=2, sticky="ew", padx=4, pady=(6, 0))
        self._info(lab_outils, "outils")
        self.v_outils: dict[str, tk.BooleanVar] = {}
        for i, o in enumerate(OUTILS_STANDARD):
            self.v_outils[o] = tk.BooleanVar()
            cocher = ttk.Checkbutton(outils, text=o, variable=self.v_outils[o])
            cocher.grid(row=0, column=i, sticky="w", padx=(0, 6))
            self._info(cocher, "outils")
        lab_autres = ttk.Label(outils, text="Autres (virgules) :")
        lab_autres.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.v_outils_autres = tk.StringVar()
        e_autres = ttk.Entry(outils, textvariable=self.v_outils_autres)
        e_autres.grid(row=1, column=2, columnspan=6, sticky="ew", pady=(4, 0))
        self._info(lab_autres, "outils_autres")
        self._info(e_autres, "outils_autres")
        ttk.Label(outils, text='ex. mcp__ghidra__*  si Ghidra est branché sur Claude Code',
                  foreground="gray").grid(row=2, column=2, columnspan=6, sticky="w")

        # --- OpenCode
        oc = ttk.LabelFrame(cadre, text="OpenCode", padding=6)
        oc.grid(row=2, column=0, sticky="ew", **p)
        oc.columnconfigure(1, weight=1)
        self.v_cible = tk.StringVar(value="global")
        rb_global = ttk.Radiobutton(oc, text="Config globale (tous les projets) :", value="global",
                                    variable=self.v_cible)
        rb_global.grid(row=0, column=0, sticky="w")
        ttk.Label(oc, text=str(opencode_config.fichier_config_globale()), foreground="gray") \
            .grid(row=0, column=1, columnspan=2, sticky="w")
        rb_projet = ttk.Radiobutton(oc, text="Un seul projet :", value="projet",
                                    variable=self.v_cible)
        rb_projet.grid(row=1, column=0, sticky="w")
        self.v_projet_oc = tk.StringVar()
        ttk.Entry(oc, textvariable=self.v_projet_oc).grid(row=1, column=1, sticky="ew", padx=4)
        ttk.Button(oc, text="Parcourir...", command=lambda: self._choisir(self.v_projet_oc)).grid(row=1, column=2)
        self._info(rb_global, "oc_global")
        self._info(rb_projet, "oc_projet")

        self.v_agents = tk.BooleanVar(value=True)
        ch_agents = ttk.Checkbutton(oc, text="Ajouter les règles de délégation à l'AGENTS.md de :",
                                    variable=self.v_agents)
        ch_agents.grid(row=2, column=0, sticky="w", pady=(6, 0))
        self._info(ch_agents, "agents")
        self.v_projet_agents = tk.StringVar()
        ttk.Entry(oc, textvariable=self.v_projet_agents).grid(row=2, column=1, sticky="ew", padx=4, pady=(6, 0))
        ttk.Button(oc, text="Parcourir...", command=lambda: self._choisir(self.v_projet_agents)) \
            .grid(row=2, column=2, pady=(6, 0))

        # --- Boutons
        b = ttk.Frame(cadre)
        b.grid(row=3, column=0, sticky="ew", **p)
        bt_enr = ttk.Button(b, text="Enregistrer", command=self.enregistrer)
        bt_enr.pack(side="left")
        bt_test = ttk.Button(b, text="Tester", command=lambda: self.tester(rapide=False))
        bt_test.pack(side="left", padx=6)
        self.v_reel = tk.BooleanVar()
        ch_reel = ttk.Checkbutton(b, text="avec un vrai appel à Claude (quelques centimes)",
                                  variable=self.v_reel)
        ch_reel.pack(side="left")
        ttk.Button(b, text="Fermer", command=self.r.destroy).pack(side="right")
        bt_desinst = ttk.Button(b, text="Désinstaller...", command=self.desinstaller)
        bt_desinst.pack(side="right", padx=6)
        bt_guide = ttk.Button(b, text="Guide...", command=self.ouvrir_guide)
        bt_guide.pack(side="right", padx=6)
        self._info(bt_enr, "enregistrer")
        self._info(bt_test, "tester")
        self._info(ch_reel, "reel")
        self._info(bt_guide, "guide")
        self._info(bt_desinst, "desinstaller")

        # --- Journal
        self.t_journal = tk.Text(cadre, height=10, wrap="word", state="disabled", font=("Consolas", 9))
        self.t_journal.grid(row=4, column=0, sticky="nsew", **p)
        cadre.rowconfigure(4, weight=1)

    def _remplir(self) -> None:
        c = self.cfg
        self.v_dossier.set(c.dossier_par_defaut)
        for d in c.dossiers_autorises:
            self.l_dossiers.insert("end", d)
        self.v_mode.set(next((m[1] for m in MODES if m[0] == c.mode_permission), MODES[0][1]))
        self.v_modele.set(c.modele or MODELE_DEFAUT)
        self.v_etapes.set(c.max_etapes)
        self.v_delai.set(c.delai_attente)
        for o, v in self.v_outils.items():
            v.set(o in c.outils_autorises)
        self.v_outils_autres.set(", ".join(o for o in c.outils_autorises if o not in OUTILS_STANDARD))
        etat = lire_etat()
        projets = etat.get("projets_agents") or []
        self.v_projet_agents.set(projets[-1] if projets else c.dossier_par_defaut)
        self._maj_timeout()

    # ------------------------------------------------------------------ petites aides

    def _choisir(self, var: tk.StringVar) -> None:
        d = filedialog.askdirectory(initialdir=var.get() or None, parent=self.r)
        if d:
            var.set(str(Path(d)))

    def _ajouter_dossier(self) -> None:
        d = filedialog.askdirectory(parent=self.r)
        if d:
            self.l_dossiers.insert("end", str(Path(d)))

    def _retirer_dossier(self) -> None:
        for i in reversed(self.l_dossiers.curselection()):
            self.l_dossiers.delete(i)

    def _maj_timeout(self) -> None:
        try:
            d = int(self.v_delai.get())
            self.l_timeout.config(text=f"-> timeout OpenCode {(d + opencode_config.MARGE_TIMEOUT_S) * 1000} ms")
        except (tk.TclError, ValueError):
            self.l_timeout.config(text="")

    def journal(self, texte: str) -> None:
        self.t_journal.config(state="normal")
        self.t_journal.insert("end", texte + "\n")
        self.t_journal.see("end")
        self.t_journal.config(state="disabled")

    def _voyant(self, nom: str, ok: bool | None, texte: str) -> None:
        couleur = {True: "#1a7f37", False: "#cf222e", None: "#9a6700"}[ok]
        self.voyants[nom].config(text=texte, foreground=couleur)

    def _lire_file(self) -> None:
        try:
            while True:
                action, *args = self.file.get_nowait()
                getattr(self, action)(*args)
        except queue.Empty:
            pass
        self.r.after(100, self._lire_file)

    def _en_fond(self, travail) -> None:
        threading.Thread(target=travail, daemon=True).start()

    # ------------------------------------------------------------------ lecture du formulaire

    def _config_du_formulaire(self) -> Config:
        mode_txt = self.v_mode.get()
        mode = next((m[0] for m in MODES if m[1] == mode_txt), "plan")
        outils = [o for o, v in self.v_outils.items() if v.get()]
        outils += [o.strip() for o in self.v_outils_autres.get().split(",") if o.strip() and o.strip() not in outils]
        modele = self.v_modele.get().strip()
        cfg = Config(**{**self.cfg.__dict__})  # garde les reglages non affiches (chemin_claude...)
        cfg.dossier_par_defaut = self.v_dossier.get().strip()
        cfg.dossiers_autorises = list(self.l_dossiers.get(0, "end"))
        cfg.mode_permission = mode
        cfg.modele = "" if modele in ("", MODELE_DEFAUT) else modele
        if cfg.modele and cfg.modele not in cfg.modeles_autorises:
            cfg.modeles_autorises = [*cfg.modeles_autorises, cfg.modele]
        cfg.max_etapes = int(self.v_etapes.get())
        cfg.delai_attente = int(self.v_delai.get())
        cfg.outils_autorises = outils
        return cfg

    # ------------------------------------------------------------------ actions

    def enregistrer(self) -> None:
        try:
            cfg = self._config_du_formulaire()
        except (tk.TclError, ValueError) as e:
            messagebox.showerror("Réglages invalides", str(e), parent=self.r)
            return
        if not cfg.dossier_par_defaut or not Path(cfg.dossier_par_defaut).is_dir():
            messagebox.showerror("Dossier de travail", "Choisissez un dossier de travail existant.", parent=self.r)
            return
        fichier_oc = None
        if self.v_cible.get() == "projet":
            projet = self.v_projet_oc.get().strip()
            if not projet or not Path(projet).is_dir():
                messagebox.showerror("Projet OpenCode", "Choisissez le dossier du projet OpenCode.", parent=self.r)
                return
            fichier_oc = opencode_config.fichier_config_projet(projet)
        projets = []
        if self.v_agents.get():
            pa = self.v_projet_agents.get().strip()
            if not pa or not Path(pa).is_dir():
                messagebox.showerror("AGENTS.md", "Choisissez le dossier du projet pour les règles de délégation.",
                                     parent=self.r)
                return
            projets.append(pa)
        try:
            lignes = installer(cfg, fichier_oc, projets)
        except opencode_config.ErreurConfigOpenCode as e:
            self.journal(f"ECHEC : {e}")
            messagebox.showerror("Config OpenCode invalide", str(e), parent=self.r)
            return
        except (ValueError, OSError) as e:
            self.journal(f"ECHEC : {e}")
            messagebox.showerror("Échec", str(e), parent=self.r)
            return
        self.cfg = cfg
        self.journal("--- Enregistrement")
        for l in lignes:
            self.journal(l)
        self.tester(rapide=True)

    def tester(self, rapide: bool) -> None:
        """rapide = voyants seulement (sans demarrer le serveur) ; sinon diagnostic complet."""
        reel = self.v_reel.get() and not rapide
        if not rapide:
            self.journal("--- Test" + (" (avec appel reel a Claude)" if reel else "") + "...")

        def travail():
            from . import diagnostic
            res = diagnostic.verifier_tout(reel=reel, avec_serveur=not rapide)
            self.file.put(("_afficher_verifs", res, not rapide))

        self._en_fond(travail)

    def _afficher_verifs(self, res, detaille: bool) -> None:
        par_nom = {v.nom: v for v in res}

        def pire(*noms):
            vs = [par_nom[n] for n in noms if n in par_nom]
            if not vs:
                return None
            for v in vs:
                if v.ok is False:
                    return v
            for v in vs:
                if v.ok is None:
                    return v
            return vs[0]

        v = pire("Claude Code installe", "Claude Code connecte")
        if v:
            self._voyant("Claude Code", v.ok, "connecté" if v.ok else ("à vérifier" if v.ok is None else "problème"))
        v = par_nom.get("OpenCode installe")
        if v:
            self._voyant("OpenCode", v.ok, v.detail if v.ok else "introuvable")
        v = pire("Config OpenCode lisible", "Pont declare dans OpenCode", "Chemin de l'exe dans OpenCode",
                 "Timeout OpenCode", "codemode coupe")
        if v:
            self._voyant("Pont dans OpenCode", v.ok, "déclaré" if v.ok else "à enregistrer" if
                         v.nom == "Pont declare dans OpenCode" else "à corriger")
        if detaille:
            from .diagnostic import rapport_texte
            self.journal(rapport_texte(res))
        else:
            for v in res:
                if v.ok is False:
                    self.journal(f"À corriger - {v.nom} : {v.detail}")

    def ouvrir_guide(self) -> None:
        guide = chemin_guide()
        if guide is None:
            messagebox.showinfo("Guide", "Guide d'utilisation introuvable.", parent=self.r)
            return
        try:
            if guide.suffix == ".html":
                webbrowser.open(guide.as_uri())
            else:
                os.startfile(str(guide))  # type: ignore[attr-defined]  # Windows
        except OSError as e:
            self.journal(f"Impossible d'ouvrir le guide : {e}")

    def desinstaller(self) -> None:
        rep = messagebox.askyesnocancel(
            "Désinstaller",
            "Retirer le pont de la configuration d'OpenCode et les règles des AGENTS.md ?\n\n"
            "Oui = retirer ET supprimer l'historique des tâches et les réglages\n"
            "Non = retirer, mais garder l'historique et les réglages\n"
            "Annuler = ne rien faire",
            parent=self.r)
        if rep is None:
            return
        self.journal("--- Désinstallation")
        for l in desinstaller(supprimer_donnees=rep):
            self.journal(l)
        self.tester(rapide=True)


def main() -> int:
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # texte net sur ecrans haute resolution
        except (AttributeError, OSError):
            pass
    racine = tk.Tk()
    try:
        ttk.Style(racine).theme_use("vista" if os.name == "nt" else "clam")
    except tk.TclError:
        pass
    Fenetre(racine)
    racine.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
