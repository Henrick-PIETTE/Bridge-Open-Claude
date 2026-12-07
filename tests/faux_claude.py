# -*- coding: utf-8 -*-
"""
Faux 'claude' pour les tests (ne coute rien). Lance via faux_claude.cmd.
Comportement selon la consigne (lue sur stdin) :
  DORMIR  -> attend 60 s (tache longue, pour tester delai/annulation)
  PLANTE  -> sort en erreur sans rien ecrire sur stdout
  ERREUR  -> renvoie un resultat JSON is_error
  sinon   -> renvoie "ECHO:<consigne>|model=<--model>|resume=<--resume>"
"""

import json
import sys
import time
import uuid

args = sys.argv[1:]


def opt(nom):
    return args[args.index(nom) + 1] if nom in args else ""


consigne = sys.stdin.buffer.read().decode("utf-8")
if "DORMIR" in consigne:
    time.sleep(60)
if "PLANTE" in consigne:
    sys.stderr.write("faux plantage\n")
    sys.exit(3)

resultat = {
    "type": "result",
    "subtype": "error_during_execution" if "ERREUR" in consigne else "success",
    "is_error": "ERREUR" in consigne,
    "result": "" if "ERREUR" in consigne else
    f"ECHO:{consigne}|model={opt('--model')}|resume={opt('--resume')}|mode={opt('--permission-mode')}",
    "session_id": opt("--resume") or str(uuid.uuid4()),
    "total_cost_usd": 0.0125,
    "num_turns": 1,
}
sys.stdout.buffer.write(json.dumps(resultat, ensure_ascii=False).encode("utf-8"))
