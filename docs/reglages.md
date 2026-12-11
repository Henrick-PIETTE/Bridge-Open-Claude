# Réglages et ligne de commande

Référence complète des réglages de Bridge-Open-Claude. Pour une prise en main, voir d'abord le
[Guide d'utilisation](guide-utilisateur.md).

## Sommaire

1. [Ordre de priorité](#1-ordre-de-priorité)
2. [Le fichier bridge.toml](#2-le-fichier-bridgetoml)
3. [Variables d'environnement PONT_*](#3-variables-denvironnement-pont_)
4. [L'entrée dans opencode.json](#4-lentrée-dans-opencodejson)
5. [Ligne de commande](#5-ligne-de-commande)
6. [Déploiement scripté](#6-déploiement-scripté)
7. [Le dossier taches_claude](#7-le-dossier-taches_claude)

---

## 1. Ordre de priorité

Pour chaque réglage, la première source trouvée gagne :

1. les variables d'environnement `PONT_*` (en général dans le bloc `environment` de l'entrée OpenCode) ;
2. le fichier `bridge.toml` ;
3. les valeurs par défaut.

## 2. Le fichier bridge.toml

Le fichier `bridge.toml` se trouve **à côté de `bridge-open-claude.exe`**
(par défaut `%LOCALAPPDATA%\Programs\BridgeOpenClaude\bridge.toml`). La variable `PONT_CONFIG`
permet d'utiliser un autre fichier.

Il est écrit par la fenêtre de configuration (bouton **Enregistrer**), avec un commentaire au-dessus
de chaque réglage. Il peut aussi être modifié à la main ; les réglages sont lus au démarrage du pont,
il faut donc relancer OpenCode après une modification.

Le setup ne livre pas de `bridge.toml` : sans ce fichier, les valeurs par défaut s'appliquent, et la
fenêtre de configuration le crée.

| Réglage | Défaut | Rôle |
|---|---|---|
| `dossier_par_defaut` | `""` | Dossier où Claude travaille quand le modèle local ne précise pas `dossier`. |
| `dossiers_autorises` | `[]` | Autres dossiers permis. Le modèle local ne peut envoyer Claude que dans `dossier_par_defaut`, un de ces dossiers, ou l'un de leurs sous-dossiers. |
| `mode_permission` | `"plan"` | `plan`, `acceptEdits`, `dontAsk`, `auto` ou `manual` (voir le [guide](guide-utilisateur.md#cadre--claude-code-)). `default` est converti en `manual` ; `bypassPermissions` est refusé. |
| `outils_autorises` | `["Read", "Grep", "Glob", "Edit", "Write", "WebSearch", "WebFetch"]` | Outils que Claude utilise sans demander. Accepte les motifs comme `"mcp__ghidra__*"`. |
| `max_etapes` | `30` | Nombre maximum d'étapes (tours) par tâche. Limite la durée et le coût. |
| `modele` | `""` | Modèle par défaut : `""` = celui de Claude Code, sinon `"haiku"`, `"sonnet"`, `"opus"`… |
| `modeles_autorises` | `["haiku", "sonnet", "opus"]` | Modèles que le modèle local a le droit de demander. Liste vide = tous. `modele` doit en faire partie. |
| `delai_attente` | `900` | Attente maximale de `confier_a_claude` et `continuer_avec_claude`, en secondes. Au-delà, le modèle local reçoit un numéro de tâche et Claude continue. |
| `delai_max_tache` | `21600` | Durée maximale d'une tâche, en secondes (6 h). Au-delà, elle est arrêtée. |
| `chemin_claude` | `""` | Chemin de `claude.exe`. `""` = recherche dans le PATH, puis dans `%USERPROFILE%\.local\bin\claude.exe`. |
| `dossier_donnees` | `""` | Dossier des tâches. `""` = `taches_claude\` à côté de l'exe ; s'il n'est pas inscriptible, `%LOCALAPPDATA%\BridgeOpenClaude\taches_claude`. |

Règles de validation (un fichier invalide est signalé par **Tester** et par `--test`) :

- un réglage inconnu (faute de frappe) est refusé ;
- `max_etapes`, `delai_attente` et `delai_max_tache` doivent être des entiers positifs ;
- les listes peuvent s'écrire `["a", "b"]` ou `"a, b"` ;
- les chemins Windows s'écrivent de préférence entre apostrophes (`'D:\Projet'`), ce qui évite de
  doubler les `\`.

Exemple :

```toml
[pont]
dossier_par_defaut = 'D:\Projets\MonAnalyse'
dossiers_autorises = ['D:\Projets\Outils']
mode_permission = "plan"
outils_autorises = ["Read", "Grep", "Glob", "mcp__ghidra__*"]
max_etapes = 30
modele = "sonnet"
modeles_autorises = ["haiku", "sonnet", "opus"]
delai_attente = 900
delai_max_tache = 21600
chemin_claude = ""
dossier_donnees = ""
```

### Règle du timeout

OpenCode coupe tout appel d'outil qui dépasse le `timeout` de l'entrée du pont. Ce `timeout` doit
donc être **plus grand** que `delai_attente`. La fenêtre de configuration et `--installer` le
calculent automatiquement : `timeout` = (`delai_attente` + 60 s) × 1000, en millisecondes
(900 s → `960000`).

Après une modification de `delai_attente` à la main dans `bridge.toml`, il faut cliquer sur
**Enregistrer** dans la fenêtre (ou relancer `--installer`) pour recalculer le `timeout`.

## 3. Variables d'environnement PONT_*

Elles sont prioritaires sur `bridge.toml`. On les place en général dans le bloc `environment` de
l'entrée OpenCode, par exemple pour qu'un projet utilise un autre dossier ou un autre mode.

| Variable | Réglage | Format |
|---|---|---|
| `PONT_DOSSIER` | `dossier_par_defaut` | chemin |
| `PONT_DOSSIERS_AUTORISES` | `dossiers_autorises` | chemins séparés par `;` |
| `PONT_MODE` | `mode_permission` | texte |
| `PONT_OUTILS` | `outils_autorises` | séparés par des virgules |
| `PONT_MAX_ETAPES` | `max_etapes` | entier |
| `PONT_MODELE` | `modele` | texte |
| `PONT_MODELES` | `modeles_autorises` | séparés par des virgules |
| `PONT_DELAI_MAX` | `delai_attente` | entier (secondes) |
| `PONT_DELAI_TACHE` | `delai_max_tache` | entier (secondes) |
| `PONT_CLAUDE` | `chemin_claude` | chemin |
| `PONT_DONNEES` | `dossier_donnees` | chemin |
| `PONT_CONFIG` | — | chemin d'un autre fichier `bridge.toml` |

Une variable vide est ignorée. La fenêtre de configuration n'affiche et n'écrit que `bridge.toml` :
elle ne tient pas compte de ces variables.

## 4. L'entrée dans opencode.json

Écrite par **Enregistrer** ou `--installer`. Fichier global :
`%USERPROFILE%\.config\opencode\opencode.json` (ou `opencode.jsonc` s'il existe ; la variable
`XDG_CONFIG_HOME` remplace `%USERPROFILE%\.config`).

Format OpenCode 2.x :

```json
{
  "mcp": {
    "servers": {
      "bridge-open-claude": {
        "type": "local",
        "command": ["C:\\Users\\<nom>\\AppData\\Local\\Programs\\BridgeOpenClaude\\bridge-open-claude.exe"],
        "timeout": { "startup": 30000, "catalog": 30000, "execution": 960000 },
        "codemode": false
      }
    }
  }
}
```

Ancien format (si le fichier l'utilise déjà) :

```json
{
  "mcp": {
    "bridge-open-claude": {
      "type": "local",
      "command": ["C:\\...\\bridge-open-claude.exe"],
      "enabled": true,
      "timeout": 960000,
      "codemode": false
    }
  }
}
```

- `codemode: false` est indispensable avec OpenCode 2.x : sinon les outils sont cachés derrière un
  outil générique que les petits modèles locaux n'arrivent pas à utiliser.
- Les clés ajoutées à la main dans l'entrée (par exemple `environment`) sont conservées lors d'un
  nouvel **Enregistrer**.

Exemple avec des variables d'environnement propres à un projet :

```json
"bridge-open-claude": {
  "type": "local",
  "command": ["C:\\...\\bridge-open-claude.exe"],
  "timeout": { "startup": 30000, "catalog": 30000, "execution": 960000 },
  "codemode": false,
  "environment": { "PONT_DOSSIER": "D:\\Projets\\Autre", "PONT_MODE": "acceptEdits" }
}
```

## 5. Ligne de commande

`bridge-open-claude.exe` (dans le dossier d'installation) :

| Commande | Effet |
|---|---|
| *(sans argument)* | Serveur MCP (lancé par OpenCode). Lancé par un double-clic : ouvre la fenêtre de configuration. |
| `--configurer` | Ouvre la fenêtre de configuration. |
| `--test` | Diagnostic complet ; code de sortie 1 s'il y a un échec. |
| `--test --reel` | Idem, plus un vrai appel à Claude (modèle `haiku`, quelques centimes). |
| `--installer --silencieux [options]` | Installation sans fenêtre (voir ci-dessous). Sans `--silencieux` : ouvre la fenêtre. |
| `--desinstaller --silencieux` | Retire le pont d'OpenCode et les règles des `AGENTS.md`. Sans `--silencieux` : ouvre la fenêtre. |
| `--desinstaller --silencieux --supprimer-donnees` | Idem, et supprime l'historique des tâches et `bridge.toml`. |
| `--nettoyer-tout` | Retrait complet : retire le pont d'OpenCode et des `AGENTS.md`, supprime `bridge.toml` et l'historique, puis retire par précaution un éventuel serveur `bridge-open-claude` déclaré dans Claude Code (`claude mcp`). Utile avant une réinstallation propre. |
| `--version` | Affiche la version. |
| `--help` | Affiche l'aide. |

Options de `--installer --silencieux` (elles complètent le `bridge.toml` existant) :

| Option | Effet |
|---|---|
| `--dossier DOSSIER` | Dossier de travail par défaut. |
| `--mode MODE` | `plan`, `acceptEdits`, `dontAsk`, `auto` ou `manual`. |
| `--modele MODELE` | Modèle par défaut (`haiku`, `sonnet`, `opus`). |
| `--delai SECONDES` | Attente maximale de `confier_a_claude`. |
| `--opencode-projet DOSSIER` | Déclare le pont dans l'`opencode.json` de ce projet au lieu de la config globale. |
| `--agents DOSSIER` | Ajoute les règles de délégation à `DOSSIER\AGENTS.md`. Répétable. |

## 6. Déploiement scripté

Installation complète sans aucune fenêtre, par exemple sur plusieurs postes :

```powershell
BridgeOpenClaude-Setup-0.4.0.exe /VERYSILENT
& "$env:LOCALAPPDATA\Programs\BridgeOpenClaude\bridge-open-claude.exe" --installer --silencieux `
    --dossier D:\MonProjet --mode plan --delai 900 --agents D:\MonProjet
& "$env:LOCALAPPDATA\Programs\BridgeOpenClaude\bridge-open-claude.exe" --test
```

Désinstallation silencieuse :

```powershell
& "$env:LOCALAPPDATA\Programs\BridgeOpenClaude\unins000.exe" /VERYSILENT
```

En mode silencieux, la désinstallation conserve l'historique des tâches et les réglages.

## 7. Le dossier taches_claude

Chaque tâche reçoit un numéro de la forme `AAAAMMJJ-HHMMSS-xxxx` (date, heure, 4 caractères
aléatoires), par exemple `20261207-143012-a1b2`. Fichiers créés :

| Fichier | Contenu |
|---|---|
| `<numero>.json` | État de la tâche : consigne, dossier, modèle, commande lancée, PID, état, réponse, coût, durée. |
| `<numero>.consigne.txt` | Consigne envoyée à Claude. |
| `<numero>.sortie.json` | Réponse brute de Claude Code (JSON). |
| `<numero>.erreurs.txt` | Messages d'erreur de Claude Code. Utile en cas d'échec. |
| `<numero>.fin.json` | Code de retour de Claude Code, écrit à la fin. |
| `<numero>.journalise` | Marqueur : la tâche est déjà comptée dans le journal. |
| `journal.jsonl` | Une ligne par tâche terminée : `numero`, `debut`, `etat`, `modele`, `dossier`, `cout_usd`, `duree_s`, `etapes`. |

États possibles : `en cours`, `termine`, `echec`, `arrete` (annulée, ou durée maximale dépassée).

Le champ `lancement` de `<numero>.json` indique comment la tâche a été démarrée : `wmi` (normal,
indépendante d'OpenCode) ou `direct` / `direct-breakaway` (solution de repli, voir le
[Dépannage](depannage.md#une-tâche-sarrête-quand-opencode-se-ferme)).

Ces fichiers peuvent être supprimés quand le pont n'a pas de tâche en cours ; supprimer
`journal.jsonl` remet les compteurs de coûts à zéro.
