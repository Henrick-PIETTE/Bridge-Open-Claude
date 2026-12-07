# Bridge-Open-Claude

Pont OpenCode → Claude Code : le modèle local d'OpenCode (Ollama) confie les tâches lourdes à
Claude Code (analyse de gros volumes de code, rétro-ingénierie avec Ghidra ou x64dbg, refactoring,
bogues difficiles). Livré en exécutable autonome pour Windows (aucun Python requis), avec un
installateur et une fenêtre de configuration.

```
OpenCode (modèle local)
   │  appelle l'outil MCP "confier_a_claude"
   ▼
bridge-open-claude.exe ──(WMI)──► exécuteur ──► claude -p  (Claude Code sans fenêtre)
   ▲                                              │ travaille dans le dossier du projet
   └──────────── résultat (taches_claude\) ◄──────┘
```

Chaque tâche tourne dans un processus détaché d'OpenCode : si OpenCode se ferme, Claude finit son
travail, et le résultat se récupère ensuite avec `etat_tache_claude`.

## Documentation

- [Guide d'utilisation](docs/guide-utilisateur.md) : installation, fenêtre de configuration, usage
  depuis OpenCode, exemples Ghidra / x64dbg, désinstallation.
- [Réglages et ligne de commande](docs/reglages.md) : `bridge.toml`, variables `PONT_*`, entrée
  `opencode.json`, options de l'exe, déploiement scripté.
- [Dépannage](docs/depannage.md) : lecture du test, problèmes fréquents, retour en arrière.
- [Notes de version](CHANGELOG.md).

Les guides sont aussi installés avec le programme (menu Démarrer → **Bridge-Open-Claude**).

## Installation rapide

Prérequis : Windows 10/11 64 bits, [Claude Code](https://claude.com/claude-code) installé **et
connecté** (`claude`, puis `/login`), [OpenCode](https://opencode.ai) avec un modèle local.

1. Télécharger `BridgeOpenClaude-Setup-x.y.z.exe` depuis la page des versions (Releases) et le lancer.
   Aucun droit administrateur n'est demandé.
2. Dans la fenêtre **Configurer Bridge-Open-Claude** qui s'ouvre à la fin : choisir le dossier de
   travail et le mode (`plan` = Claude ne modifie rien), cocher les règles de délégation pour le
   projet, puis cliquer sur **Enregistrer** et **Tester**.
3. Relancer OpenCode.

Le détail de chaque étape est dans le [guide d'utilisation](docs/guide-utilisateur.md#2-installer).

## Outils exposés au modèle local

| Outil | Rôle |
|---|---|
| `confier_a_claude(tache, dossier, modele)` | Confie une tâche et attend (jusqu'à `delai_attente`) ; au-delà, renvoie un numéro sans arrêter Claude. |
| `continuer_avec_claude(session_id, message, dossier, modele)` | Suite d'une conversation Claude. |
| `lancer_tache_claude(tache, dossier, modele)` | Lance sans attendre, renvoie un numéro. |
| `etat_tache_claude(numero)` | En cours / terminé, avec résultat, coût et durée. |
| `lister_taches_claude(nombre)` | Tâches récentes et coûts cumulés (jour, 30 jours, total). |
| `annuler_tache_claude(numero)` | Arrête une tâche en cours. |

`modele` est limité à `modeles_autorises` ; `dossier` doit être le dossier de travail, un des
`dossiers_autorises` ou l'un de leurs sous-dossiers.

## Bon à savoir

- **Claude ne voit pas la conversation d'OpenCode** : la consigne transmise doit se suffire à
  elle-même. Pour du code décompilé, le plus fiable est de l'écrire dans un fichier du projet et
  d'en donner le chemin à Claude.
- **Chaque appel consomme le quota ou l'abonnement Claude** : le coût est affiché avec chaque
  résultat et cumulé dans `taches_claude\journal.jsonl`.
- **Sécurité** : mode `plan` par défaut, dossiers et modèles limités à des listes autorisées,
  `bypassPermissions` refusé.
- Les exécutables ne sont pas signés : SmartScreen ou l'antivirus peuvent afficher un avertissement
  (voir le [dépannage](docs/depannage.md#alerte-de-lantivirus-ou-de-smartscreen)).

## Développement

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1   # .venv + tests + 2 exe + guides HTML + setup (Inno Setup 6)
.venv\Scripts\python -m pytest                       # tests avec un faux Claude (gratuit)
.venv\Scripts\python outils\essai_mcp.py --exe dist\bridge-open-claude\bridge-open-claude.exe [--reel]
```

- `pont_claude/` : `serveur` (outils MCP), `taches` (processus détachés, WMI), `executeur`, `config`,
  `opencode_config` (fusion opencode.json), `agents_md`, `installation`, `diagnostic`, `gui`, `cli`.
- `bridge-open-claude.spec` : deux exe (console pour OpenCode, fenêtre pour la configuration)
  partageant les mêmes bibliothèques.
- `installer.iss` : installateur Inno Setup. Versions figées : `requirements-lock.txt` (mcp 2.3.0,
  PyInstaller 6.22.3, Python 3.14).
- `AGENTS.md` du dépôt = règles installées chez l'utilisateur (`pont_claude/agents_md.py`, vérifié
  par les tests).
- `bridge.toml` et `opencode.json` du dépôt : réglages d'exemple pour le développement.
- `outils/docs_html.py` : guides Markdown → pages HTML livrées avec le setup.
- Publication d'une version : [procédure](docs/publier-une-version.md).

## Licence

[MIT](LICENSE).
