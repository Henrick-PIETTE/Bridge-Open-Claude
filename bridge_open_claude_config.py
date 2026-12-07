# -*- coding: utf-8 -*-
"""Point d'entree de la fenetre de configuration (compile sans console :
bridge-open-claude-config.exe, utilise par le menu Demarrer et l'installateur)."""

import sys

from pont_claude.gui import main

if __name__ == "__main__":
    sys.exit(main())
