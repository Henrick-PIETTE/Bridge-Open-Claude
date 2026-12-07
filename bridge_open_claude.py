# -*- coding: utf-8 -*-
"""
BRIDGE-OPEN-CLAUDE : pont OpenCode -> Claude Code (point d'entree console).

Version script  :  .venv\\Scripts\\python bridge_open_claude.py [options]
Version compilee:  bridge-open-claude.exe [options]      (voir build.ps1)
Options : --help
"""

import sys

from pont_claude.cli import main

if __name__ == "__main__":
    sys.exit(main())
