# Notes de version

Toutes les évolutions notables de Bridge-Open-Claude.
Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) ; numérotation
[SemVer](https://semver.org/lang/fr/).

## [0.4.0] - 2026-12-11

### Ajouté
- Icône de l'application (fenêtre, exécutables, installateur, raccourcis du menu Démarrer).
- Infobulles d'aide au survol de chaque réglage de la fenêtre de configuration.
- Bouton **Guide…** dans la fenêtre : ouvre le guide d'utilisation (avec des exemples de prompts).
- Exemples de prompts dans le guide (développement général et rétro-ingénierie en cadre légitime).
- Ligne de commande `--nettoyer-tout` : retrait complet (OpenCode + réglages + historique) avec, en plus,
  un nettoyage défensif d'un éventuel serveur `bridge-open-claude` déclaré dans Claude Code (`claude mcp`).

### Modifié
- Descriptions des outils et règles de délégation (`AGENTS.md`) condensées : moins de contexte consommé
  à chaque appel par le modèle local, sans changement d'API ni de comportement.

## [0.3.0] - 2026-12-07

Première version publiée.

### Ajouté
- Documentation : [guide d'utilisation](docs/guide-utilisateur.md), [réglages et ligne de commande](docs/reglages.md),
  [dépannage](docs/depannage.md), [procédure de publication](docs/publier-une-version.md) et ces notes de version.
  Les guides sont livrés avec le setup, en pages HTML, et accessibles depuis le menu Démarrer.
- Licence MIT.
- Fenêtre de configuration (`bridge-open-claude-config.exe`) : voyants d'état (Claude Code, OpenCode, pont
  déclaré), réglages, enregistrement, diagnostic, désinstallation.
- Installateur `BridgeOpenClaude-Setup-x.y.z.exe` (Inno Setup), sans droits administrateur,
  dans `%LOCALAPPDATA%\Programs\BridgeOpenClaude`.
- Déclaration automatique du pont dans `opencode.json` : fusion, sauvegarde `.bak` horodatée, respect du
  format existant, `timeout` calculé, `codemode` coupé ; un fichier invalide n'est jamais modifié.
- Ajout et retrait des règles de délégation dans `AGENTS.md`, entre balises.
- Désinstallation sûre (Windows, fenêtre ou `--desinstaller`) qui retire exactement ce qui a été ajouté.
- Outils `lister_taches_claude` (tâches récentes et coûts cumulés) et `annuler_tache_claude`.
- Paramètre `modele` sur les outils, limité par `modeles_autorises`.
- Dossiers autorisés (`dossiers_autorises`) : Claude ne peut travailler que dans les dossiers permis.
- Journal des coûts `taches_claude\journal.jsonl`.
- Ligne de commande : `--configurer`, `--installer --silencieux`, `--desinstaller`, `--test [--reel]`, `--version`.

## [0.2.0] - 2026-12-07

### Ajouté
- Exécutable autonome (PyInstaller, mode onedir) : Python n'est plus nécessaire sur la machine.
- Tâches détachées lancées via WMI : une tâche survit à la fermeture d'OpenCode.
- `confier_a_claude` n'arrête plus Claude au-delà du délai d'attente : il renvoie un numéro de tâche.
- Réglages dans `bridge.toml`, surchargeables par les variables `PONT_*`.
- Script de compilation `build.ps1` et essai de bout en bout `outils/essai_mcp.py`.

### Modifié
- Migration de mcp 1.x (FastMCP) vers mcp 2.3 ; dépendances figées.
- `opencode.json` au format OpenCode 2.x (`mcp.servers`, `timeout.execution`, `codemode: false`).

### Sécurité
- Le mode `bypassPermissions` de Claude Code est refusé.

## Version initiale (non numérotée) - 2026-12-07

### Ajouté
- Première version : script Python (FastMCP, mcp 1.x) exposant `confier_a_claude` à OpenCode.
