# -*- coding: utf-8 -*-
"""
Gestion des taches Claude Code.

Chaque tache = un processus "claude -p" DETACHE du pont :
  - la consigne est lue depuis   <numero>.consigne.txt   (entree standard)
  - la reponse JSON est ecrite   <numero>.sortie.json    (sortie standard)
  - les erreurs sont ecrites     <numero>.erreurs.txt
  - l'etat est suivi dans        <numero>.json

Comme Claude ecrit lui-meme dans ses fichiers, une tache continue meme si OpenCode
ferme le pont ; on retrouve son resultat au prochain etat_tache_claude.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

from .config import Config, dossier_application, dossier_autorise

FORMAT_NUMERO = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")

EN_COURS, TERMINE, ECHEC, ARRETE = "en cours", "termine", "echec", "arrete"

# Variables a ne pas transmettre a Claude : marqueurs de session Claude Code
# (un "claude" lance depuis Claude Code se croirait imbrique) et variables PyInstaller.
_ENV_A_RETIRER = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "_MEIPASS2", "_PYI_")


# ---------------------------------------------------------------------------
# Outils systeme (Windows)
# ---------------------------------------------------------------------------

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.OpenProcess.restype = wintypes.HANDLE
    _k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    _k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    _k32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    _k32.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4

    _QUERY = 0x1000  # PROCESS_QUERY_LIMITED_INFORMATION
    _STILL_ACTIVE = 259

    def _heure_creation(pid: int) -> int | None:
        h = _k32.OpenProcess(_QUERY, False, pid)
        if not h:
            return None
        try:
            t = [wintypes.FILETIME() for _ in range(4)]
            if not _k32.GetProcessTimes(h, *(ctypes.byref(x) for x in t)):
                return None
            return (t[0].dwHighDateTime << 32) | t[0].dwLowDateTime
        finally:
            _k32.CloseHandle(h)

    def _processus_vivant(pid: int, creation: int | None) -> bool:
        h = _k32.OpenProcess(_QUERY, False, pid)
        if not h:
            return False
        try:
            code = wintypes.DWORD()
            if not _k32.GetExitCodeProcess(h, ctypes.byref(code)) or code.value != _STILL_ACTIVE:
                return False
        finally:
            _k32.CloseHandle(h)
        # meme PID mais autre processus (PID reutilise) -> la tache est finie
        return creation is None or _heure_creation(pid) == creation

    def _tuer(pid: int) -> None:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)

    def preparer_processus_enfants() -> None:
        """L'exe PyInstaller modifie le chemin de recherche des DLL, herite par les enfants :
        on le remet a zero pour que claude.exe demarre dans un environnement normal."""
        if getattr(sys, "frozen", False):
            _k32.SetDllDirectoryW(None)

    def _demarrer_hors_job(ligne: str, dossier: str, env: dict[str, str]) -> int:
        """Demarre un processus via WMI (Win32_Process.Create) : il est cree par le service
        WMI, donc hors du job d'OpenCode (KILL_ON_JOB_CLOSE) et hors de notre arbre de
        processus. Renvoie son PID."""
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        try:
            wmi = win32com.client.GetObject(r"winmgmts:\\.\root\cimv2")
            classe = wmi.Get("Win32_Process")
            demarrage = wmi.Get("Win32_ProcessStartup").SpawnInstance_()
            demarrage.ShowWindow = 0  # SW_HIDE : pas de fenetre console visible
            demarrage.EnvironmentVariables = [f"{k}={v}" for k, v in env.items() if k and not k.startswith("=")]
            params = classe.Methods_("Create").InParameters.SpawnInstance_()
            params.CommandLine = ligne
            params.CurrentDirectory = dossier
            params.ProcessStartupInformation = demarrage
            res = classe.ExecMethod_("Create", params)
            if res.ReturnValue != 0:
                raise OSError(f"Win32_Process.Create a echoue (code {res.ReturnValue})")
            return int(res.ProcessId)
        finally:
            pythoncom.CoUninitialize()

else:  # Linux / macOS (non prioritaire, mais fonctionnel)
    import signal

    def _heure_creation(pid: int) -> int | None:
        return None

    def _processus_vivant(pid: int, creation: int | None) -> bool:
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        return True

    def _tuer(pid: int) -> None:
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass

    def preparer_processus_enfants() -> None:
        pass

    def _demarrer_hors_job(ligne: str, dossier: str, env: dict[str, str]) -> int:
        raise OSError("lancement WMI disponible seulement sous Windows")


# ---------------------------------------------------------------------------
# Gestionnaire
# ---------------------------------------------------------------------------

def _ecrire_json(fichier: Path, donnees: dict) -> None:
    """Ecriture atomique (pas de fichier a moitie ecrit si on lit en meme temps)."""
    tmp = fichier.with_suffix(".tmp")
    tmp.write_text(json.dumps(donnees, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, fichier)


def localiser_claude(chemin_claude: str = "") -> str | None:
    """Emplacement de l'executable claude, ou None s'il est introuvable.
    chemin_claude : valeur de config (prioritaire si elle pointe un fichier existant)."""
    if chemin_claude and Path(chemin_claude).is_file():
        return chemin_claude
    chemin = shutil.which("claude")
    if chemin:
        return chemin
    # emplacement de l'installateur natif, au cas ou le PATH serait reduit
    natif = Path.home() / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude")
    return str(natif) if natif.is_file() else None


def _choisir_dossier_donnees(cfg: Config) -> Path:
    candidats = [Path(cfg.dossier_donnees)] if cfg.dossier_donnees else []
    candidats.append(dossier_application() / "taches_claude")
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    candidats.append(Path(base) / "BridgeOpenClaude" / "taches_claude")
    for d in candidats:
        try:
            d.mkdir(parents=True, exist_ok=True)
            essai = d / f".ecriture-{uuid.uuid4().hex[:6]}"
            essai.write_text("ok", encoding="utf-8")
            essai.unlink()
            return d
        except OSError:
            continue
    raise RuntimeError("Aucun dossier inscriptible pour ranger les taches.")


class GestionnaireTaches:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.dossier = _choisir_dossier_donnees(cfg)

    # -- outils internes ---------------------------------------------------

    def trouver_claude(self) -> str:
        if self.cfg.chemin_claude and not Path(self.cfg.chemin_claude).is_file():
            raise RuntimeError(f"chemin_claude introuvable : {self.cfg.chemin_claude}")
        chemin = localiser_claude(self.cfg.chemin_claude)
        if chemin is None:
            raise RuntimeError(
                "Commande 'claude' introuvable. Verifiez que 'claude --version' marche dans un "
                "terminal, ou renseignez chemin_claude dans bridge.toml."
            )
        return chemin

    def _commande(self, session_id: str | None, modele: str = "") -> list[str]:
        c = self.cfg
        cmd = [
            self.trouver_claude(), "-p",
            "--output-format", "json",
            "--max-turns", str(c.max_etapes),
            "--permission-mode", c.mode_permission,
        ]
        if c.outils_autorises:
            cmd += ["--allowedTools", ",".join(c.outils_autorises)]
        if modele or c.modele:
            cmd += ["--model", modele or c.modele]
        if session_id:
            cmd += ["--resume", session_id]
        return cmd

    @staticmethod
    def _environnement() -> dict[str, str]:
        return {k: v for k, v in os.environ.items() if not k.startswith(_ENV_A_RETIRER)}

    def _fichiers(self, numero: str) -> dict[str, Path]:
        return {
            "etat": self.dossier / f"{numero}.json",
            "consigne": self.dossier / f"{numero}.consigne.txt",
            "sortie": self.dossier / f"{numero}.sortie.json",
            "erreurs": self.dossier / f"{numero}.erreurs.txt",
            "fin": self.dossier / f"{numero}.fin.json",
        }

    # -- API ---------------------------------------------------------------

    def lancer(self, consigne: str, dossier: str = "", session_id: str | None = None,
               modele: str = "") -> str:
        """Demarre Claude en arriere-plan et renvoie le numero de tache."""
        dossier = (dossier or self.cfg.dossier_par_defaut).strip()
        if not dossier:
            raise ValueError("Aucun dossier de travail : passez 'dossier' ou reglez dossier_par_defaut.")
        if not Path(dossier).is_dir():
            raise ValueError(f"Dossier introuvable : {dossier}")
        if not dossier_autorise(self.cfg, dossier):
            autorises = [d for d in [self.cfg.dossier_par_defaut, *self.cfg.dossiers_autorises] if d]
            raise ValueError(f"Dossier non autorise : {dossier}. Dossiers permis (et leurs sous-dossiers) : "
                             + (", ".join(autorises) or "aucun"))
        modele = modele.strip()
        if modele and self.cfg.modeles_autorises and modele not in self.cfg.modeles_autorises:
            raise ValueError(f"Modele '{modele}' non autorise. Choix possibles : "
                             + ", ".join(self.cfg.modeles_autorises))
        if not consigne.strip():
            raise ValueError("La consigne est vide.")

        numero = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
        f = self._fichiers(numero)
        f["consigne"].write_text(consigne, encoding="utf-8")
        info = {
            "numero": numero,
            "etat": EN_COURS,
            "tache": consigne,
            "dossier": dossier,
            "reprise_de": session_id,
            "modele": modele or self.cfg.modele or "(defaut)",
            "commande": self._commande(session_id, modele),
            "debut": datetime.now().isoformat(timespec="seconds"),
            "debut_ts": time.time(),
        }
        _ecrire_json(f["etat"], info)  # lu par l'executeur

        pid, info["lancement"] = self._demarrer(f["etat"], dossier)
        info.update(pid=pid, creation=_heure_creation(pid))
        _ecrire_json(f["etat"], info)
        return numero

    def _demarrer(self, fichier_etat: Path, dossier: str) -> tuple[int, str]:
        """Demarre l'executeur de la tache, detache du pont. Renvoie (pid, methode)."""
        if getattr(sys, "frozen", False):
            cmd = [sys.executable, "--executer", str(fichier_etat)]
        else:
            cmd = [sys.executable, str(dossier_application() / "bridge_open_claude.py"),
                   "--executer", str(fichier_etat)]
        env = self._environnement()

        if os.name == "nt":
            try:
                return _demarrer_hors_job(subprocess.list2cmdline(cmd), dossier, env), "wmi"
            except Exception:  # noqa: BLE001  WMI indisponible : lancement direct
                base = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
                options = dict(cwd=dossier, env=env, close_fds=True, stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                try:
                    p = subprocess.Popen(cmd, creationflags=base | subprocess.CREATE_BREAKAWAY_FROM_JOB, **options)
                    return p.pid, "direct-breakaway"
                except OSError:
                    p = subprocess.Popen(cmd, creationflags=base, **options)
                    return p.pid, "direct"
        p = subprocess.Popen(cmd, cwd=dossier, env=env, start_new_session=True, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return p.pid, "direct"

    def etat(self, numero: str) -> dict:
        """Renvoie l'etat a jour de la tache (et fige le resultat une fois fini)."""
        numero = numero.strip()
        if not FORMAT_NUMERO.match(numero):
            return {"numero": numero, "etat": ECHEC, "reponse": f"Numero de tache invalide : {numero}"}
        f = self._fichiers(numero)
        if not f["etat"].exists():
            return {"numero": numero, "etat": ECHEC, "reponse": f"Aucune tache avec le numero {numero}."}

        info = json.loads(f["etat"].read_text(encoding="utf-8"))
        if info["etat"] != EN_COURS:
            return info

        if _processus_vivant(info["pid"], info.get("creation")):
            if time.time() - info["debut_ts"] <= self.cfg.delai_max_tache:
                return info
            _tuer(info["pid"])
            info.update(etat=ARRETE, ok=False,
                        reponse=f"Tache arretee : depassement de {self.cfg.delai_max_tache} s.")
        else:
            info.update(self._lire_resultat(f))
        info["duree_s"] = round(time.time() - info["debut_ts"])
        _ecrire_json(f["etat"], info)
        self._journaliser(info)
        return info

    # -- journal des couts ---------------------------------------------------

    @property
    def fichier_journal(self) -> Path:
        return self.dossier / "journal.jsonl"

    def _journaliser(self, info: dict) -> None:
        """Une ligne par tache terminee (une seule fois, meme si deux appels finalisent en meme temps)."""
        try:
            (self.dossier / f"{info['numero']}.journalise").open("x").close()
        except FileExistsError:
            return
        ligne = {k: info.get(k) for k in ("numero", "debut", "etat", "modele", "dossier",
                                          "cout_usd", "duree_s", "etapes")}
        with self.fichier_journal.open("a", encoding="utf-8") as j:
            j.write(json.dumps(ligne, ensure_ascii=False) + "\n")

    def bilan_couts(self) -> dict:
        """Couts cumules : aujourd'hui, 30 derniers jours, total."""
        aujourdhui = datetime.now().strftime("%Y-%m-%d")
        limite_30j = datetime.fromtimestamp(time.time() - 30 * 86400).strftime("%Y-%m-%d")
        bilan = {"aujourdhui": 0.0, "30_jours": 0.0, "total": 0.0, "taches": 0}
        if not self.fichier_journal.exists():
            return bilan
        for l in self.fichier_journal.read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(l)
            except json.JSONDecodeError:
                continue
            cout = d.get("cout_usd") or 0.0
            jour = (d.get("debut") or "")[:10]
            bilan["total"] += cout
            bilan["taches"] += 1
            if jour == aujourdhui:
                bilan["aujourdhui"] += cout
            if jour >= limite_30j:
                bilan["30_jours"] += cout
        return bilan

    # -- liste / annulation ----------------------------------------------------

    def lister(self, nombre: int = 10) -> list[dict]:
        """Les taches les plus recentes (etat mis a jour)."""
        numeros = sorted((f.stem for f in self.dossier.glob("*.json") if FORMAT_NUMERO.match(f.stem)),
                         reverse=True)
        return [self.etat(n) for n in numeros[:max(1, nombre)]]

    def annuler(self, numero: str) -> dict:
        info = self.etat(numero)
        if info.get("etat") != EN_COURS:
            return info
        _tuer(info["pid"])
        f = self._fichiers(info["numero"])
        info.update(etat=ARRETE, ok=False, reponse="Tache annulee a la demande.",
                    duree_s=round(time.time() - info["debut_ts"]))
        _ecrire_json(f["etat"], info)
        self._journaliser(info)
        return info

    @staticmethod
    def _lire_resultat(f: dict[str, Path]) -> dict:
        texte = f["sortie"].read_text(encoding="utf-8", errors="replace").strip() if f["sortie"].exists() else ""
        erreurs = f["erreurs"].read_text(encoding="utf-8", errors="replace").strip() if f["erreurs"].exists() else ""
        if not texte:
            code = "?"
            if f["fin"].exists():
                code = json.loads(f["fin"].read_text(encoding="utf-8")).get("code_retour", "?")
            return {"etat": ECHEC, "ok": False,
                    "reponse": f"Claude Code s'est arrete sans reponse (code {code}). "
                               + (erreurs[-2000:] or "(aucun message)")}
        try:
            donnees = json.loads(texte)
        except json.JSONDecodeError:
            return {"etat": TERMINE, "ok": True, "reponse": texte}
        if isinstance(donnees, list):  # format "liste de messages" : on garde le message final
            donnees = next((m for m in reversed(donnees) if isinstance(m, dict) and m.get("type") == "result"), {})
        ok = not donnees.get("is_error", False)
        reponse = donnees.get("result") or ""
        if not ok and not reponse:
            reponse = f"Erreur Claude ({donnees.get('subtype', 'inconnue')}). {erreurs[-1000:]}"
        return {
            "etat": TERMINE if ok else ECHEC,
            "ok": ok,
            "reponse": reponse,
            "session_id": donnees.get("session_id"),
            "cout_usd": donnees.get("total_cost_usd"),
            "etapes": donnees.get("num_turns"),
        }
