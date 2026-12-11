# Guide d'utilisation

Ce guide explique comment installer Bridge-Open-Claude, le configurer et l'utiliser depuis OpenCode.
Pour le détail de chaque réglage, voir [Réglages et ligne de commande](reglages.md) ; en cas de problème,
voir [Dépannage](depannage.md).

## Sommaire

1. [Ce que fait le pont](#1-ce-que-fait-le-pont)
2. [Installer](#2-installer)
3. [La fenêtre de configuration](#3-la-fenêtre-de-configuration)
4. [Ce qui est modifié sur la machine](#4-ce-qui-est-modifié-sur-la-machine)
5. [Utiliser le pont depuis OpenCode](#5-utiliser-le-pont-depuis-opencode)
6. [Exemples : Ghidra et x64dbg](#6-exemples--ghidra-et-x64dbg)
7. [Désinstaller](#7-désinstaller)

---

## 1. Ce que fait le pont

OpenCode fait travailler un modèle local (via Ollama). Ce modèle est rapide et gratuit, mais limité
pour les tâches lourdes : analyse d'un gros volume de code, refactoring sur plusieurs fichiers,
bogue difficile. Bridge-Open-Claude lui donne six outils pour **confier ces tâches à Claude Code**,
qui travaille alors dans le dossier du projet et renvoie sa réponse.

```
OpenCode (modèle local)
   │  appelle l'outil MCP "confier_a_claude"
   ▼
bridge-open-claude.exe ──(WMI)──► exécuteur ──► claude -p  (Claude Code sans fenêtre)
   ▲                                              │ travaille dans le dossier du projet
   └──────────── résultat (taches_claude\) ◄──────┘
```

À savoir avant de commencer :

- **Claude ne voit pas la conversation d'OpenCode.** Il ne reçoit que la consigne rédigée par le modèle
  local. Cette consigne doit donc se suffire à elle-même : objectif, fichiers concernés, format de réponse.
  Les règles de délégation installées dans `AGENTS.md` l'expliquent au modèle local.
- **Chaque tâche est payante** : elle consomme le quota ou l'abonnement Claude de l'utilisateur.
  Le coût est affiché avec chaque résultat et cumulé dans un journal.
- **Une tâche survit à la fermeture d'OpenCode.** Claude tourne dans un processus séparé ; le
  résultat se récupère plus tard avec son numéro de tâche.
- **Par défaut, Claude ne modifie rien** (mode `plan`) : il analyse et propose. Le mode se change
  dans la fenêtre de configuration.

## 2. Installer

### Prérequis

- Windows 10 ou 11, 64 bits.
- [Claude Code](https://claude.com/claude-code) installé **et connecté** : ouvrir un terminal, lancer
  `claude`, puis taper `/login`. Vérification : `claude --version` doit répondre.
- [OpenCode](https://opencode.ai) avec un modèle local (Ollama). OpenCode 2.x est recommandé ; l'ancien
  format de configuration est aussi pris en charge.

Python n'est **pas** nécessaire : le pont est livré en exécutable autonome.

### Installation

1. Lancer `BridgeOpenClaude-Setup-0.4.0.exe`.
   - Aucun droit administrateur n'est demandé.
   - Le programme s'installe dans `%LOCALAPPDATA%\Programs\BridgeOpenClaude`.
   - Windows SmartScreen ou l'antivirus peuvent afficher un avertissement, car l'exécutable n'est pas
     signé (voir [Dépannage](depannage.md#alerte-de-lantivirus-ou-de-smartscreen)).
2. À la fin de l'installation, laisser cochée la case **Configurer le pont maintenant** : la fenêtre
   de configuration s'ouvre (voir la section suivante).
3. Après avoir cliqué sur **Enregistrer** dans la fenêtre, **relancer OpenCode** (ou `opencode reload`).

Le menu Démarrer contient un dossier **Bridge-Open-Claude** avec :
**Configurer Bridge-Open-Claude**, les guides (**Guide d'utilisation**, **Dépannage**, **Réglages**)
et **Désinstaller Bridge-Open-Claude**.

### Mettre à jour

Lancer le setup de la nouvelle version par-dessus l'ancienne. Les réglages (`bridge.toml`) et
l'historique des tâches sont conservés. Si OpenCode est ouvert, le setup ferme le pont ; une tâche
Claude en cours à ce moment peut être interrompue : mieux vaut attendre qu'elle soit finie.

## 3. La fenêtre de configuration

Elle s'ouvre à la fin de l'installation, depuis le menu Démarrer (**Configurer Bridge-Open-Claude**),
ou par un double-clic sur `bridge-open-claude.exe`.

### Cadre « État »

Trois voyants, mis à jour à l'ouverture et après chaque action :

| Voyant | Vert | Orange / rouge |
|---|---|---|
| **Claude Code** | `connecté` | `à vérifier` (état illisible) ou `problème` (introuvable ou non connecté) |
| **OpenCode** | version trouvée (ex. `v2.4.0`) | `introuvable` : la commande `opencode` n'est pas dans le PATH |
| **Pont dans OpenCode** | `déclaré` | `à enregistrer` (pas encore déclaré) ou `à corriger` (déclaré mais mal réglé) |

Le détail des problèmes s'affiche dans le journal en bas de la fenêtre.

### Cadre « Claude Code »

| Champ | Rôle |
|---|---|
| **Dossier de travail** | Dossier où Claude travaille quand le modèle local n'en précise pas. Obligatoire, doit exister. |
| **Autres dossiers permis** | Dossiers supplémentaires où le modèle local peut envoyer Claude (boutons **Ajouter…** / **Retirer**). Les sous-dossiers sont inclus. Tout autre dossier est refusé. |
| **Mode** | Ce que Claude a le droit de faire (voir ci-dessous). |
| **Modèle par défaut** | `(défaut de Claude Code)`, `haiku`, `sonnet` ou `opus`. Le modèle local peut en demander un autre, parmi les modèles autorisés. |
| **Étapes max** | Nombre maximum d'étapes (tours) de Claude par tâche. Limite la durée et le coût. |
| **Attente max (s)** | Temps pendant lequel `confier_a_claude` attend la réponse (30 à 3600 s). Au-delà, le modèle local reçoit un numéro de tâche et Claude continue. Le timeout OpenCode correspondant est affiché à droite ; il est calculé automatiquement. |
| **Outils autorisés** | Outils que Claude utilise sans demander : `Read`, `Grep`, `Glob`, `Edit`, `Write`, `WebSearch`, `WebFetch`, `Bash`. |
| **Autres (virgules)** | Outils supplémentaires, par exemple `mcp__ghidra__*` si Ghidra est branché sur Claude Code. |

Les modes :

| Mode | Effet | Conseil |
|---|---|---|
| `plan` | Claude analyse et propose, **ne modifie rien**. | Le plus sûr ; recommandé pour commencer. |
| `acceptEdits` | Claude peut modifier les fichiers du projet. | Quand Claude doit écrire du code. |
| `dontAsk` | Tout outil absent de la liste autorisée est refusé, sans bloquer. | Contrôle strict par la liste d'outils. |
| `auto` | Claude décide seul des permissions. | À réserver aux projets sans risque. |
| `manual` | Claude demande la permission… mais personne ne peut répondre en arrière-plan. | Déconseillé : la tâche reste bloquée. |

Le mode `bypassPermissions` de Claude Code est **refusé** par le pont.

### Cadre « OpenCode »

- **Config globale (tous les projets)** : le pont est déclaré dans `%USERPROFILE%\.config\opencode\opencode.json`.
  C'est le choix habituel.
- **Un seul projet** : le pont n'est déclaré que dans l'`opencode.json` du dossier choisi.
- **Ajouter les règles de délégation à l'AGENTS.md de :** ajoute au fichier `AGENTS.md` du projet
  les consignes qui expliquent au modèle local quand et comment déléguer à Claude. Fortement conseillé :
  sans ces règles, un petit modèle local appelle rarement le pont à bon escient.

### Boutons

- **Enregistrer** : écrit les réglages, déclare le pont dans OpenCode, ajoute les règles `AGENTS.md`,
  puis affiche le compte rendu dans le journal. Il faut ensuite relancer OpenCode.
- **Tester** : diagnostic complet (réglages, Claude Code, OpenCode, démarrage du serveur MCP).
  Avec la case **avec un vrai appel à Claude**, le test envoie en plus une petite tâche à Claude
  (modèle `haiku`, quelques centimes). La lecture du résultat est expliquée dans le
  [Dépannage](depannage.md#lire-le-résultat-du-test).
- **Guide…** : ouvre ce guide d'utilisation (installation, réglages, exemples de prompts).
- **Désinstaller…** : retire le pont d'OpenCode et des `AGENTS.md`, sans supprimer le programme
  (voir [Désinstaller](#7-désinstaller)).
- **Fermer**.

## 4. Ce qui est modifié sur la machine

| Fichier | Modification |
|---|---|
| `bridge.toml` (à côté de l'exe) | Réglages du pont, réécrits à chaque **Enregistrer**. |
| `opencode.json` (global ou du projet) | Ajout ou mise à jour de l'entrée `bridge-open-claude`. |
| `AGENTS.md` du projet choisi | Ajout des règles de délégation, entre deux balises. |
| `%LOCALAPPDATA%\BridgeOpenClaude\installation.json` | Liste des fichiers modifiés, pour que la désinstallation retire exactement ce qui a été ajouté. |
| `taches_claude\` (à côté de l'exe) | Historique des tâches et journal des coûts. |

Garanties sur `opencode.json` :

- **Fusion** : les autres serveurs MCP et réglages ne sont pas touchés.
- **Sauvegarde** : une copie `opencode.json.bak-AAAAMMJJ-HHMMSS` est faite avant chaque modification.
- **Format respecté** : l'entrée est écrite dans le format que le fichier utilise déjà (format 2.x
  `mcp.servers` ou ancien format).
- **Fichier invalide jamais modifié** : s'il contient une erreur, rien n'est écrit et la ligne fautive
  est indiquée.
- Réglages calculés automatiquement : chemin de l'exe, `timeout` = attente max + 60 s, `codemode`
  coupé (les petits modèles locaux n'arrivent pas à appeler les outils avec `codemode` actif).
- Limite : les commentaires d'un fichier `.jsonc` ne peuvent pas être conservés ; ils restent dans
  la sauvegarde `.bak`, et le journal le signale.

Dans `AGENTS.md`, les règles sont placées entre des balises de début et de fin : le reste du fichier
n'est pas modifié, et un nouvel **Enregistrer** remplace les règles au lieu de les dupliquer.

## 5. Utiliser le pont depuis OpenCode

### Les six outils

| Outil | Rôle |
|---|---|
| `confier_a_claude(tache, dossier, modele)` | Confie une tâche et attend la réponse (jusqu'à l'attente max). Au-delà, renvoie un numéro de tâche sans arrêter Claude. |
| `continuer_avec_claude(session_id, message, dossier, modele)` | Envoie une question de suite dans la même conversation Claude (Claude se souvient de ce qu'il a fait). |
| `lancer_tache_claude(tache, dossier, modele)` | Lance une tâche très longue et rend la main tout de suite avec un numéro. |
| `etat_tache_claude(numero)` | Donne l'état d'une tâche : en cours, ou terminée avec le résultat, le coût et la durée. |
| `lister_taches_claude(nombre)` | Liste les tâches récentes et les coûts cumulés (aujourd'hui, 30 jours, total). |
| `annuler_tache_claude(numero)` | Arrête une tâche en cours. |

`dossier` et `modele` sont facultatifs : par défaut, le dossier de travail et le modèle par défaut
de la configuration sont utilisés.

### Demander une délégation

Avec les règles `AGENTS.md`, le modèle local décide seul de déléguer les tâches lourdes. On peut
aussi le lui demander explicitement, par exemple :

> Demande à Claude d'analyser `src/protocole.c` et `src/trames.c` et de décrire le format des trames
> échangées (champs, tailles, somme de contrôle). Réponse attendue : un tableau par type de trame.

Une bonne consigne pour Claude contient :

1. l'objectif en une phrase ;
2. les données : le code collé dans la consigne, ou mieux, le chemin d'un fichier du projet ;
3. le format de réponse attendu.

Choix du modèle : `haiku` pour une tâche simple et peu chère, `sonnet` pour la plupart des tâches,
`opus` pour une analyse très difficile.

### Exemples de prompts (développement général)

Prompts à taper dans OpenCode (à votre modèle local), qui déclenchent une délégation à Claude.
Chaque exemple suit la même recette : **objectif + données (chemins de fichiers) + format de réponse**.

- **Comprendre un gros module**
  > Demande à Claude d'analyser `src/moteur/` et de m'expliquer comment les pièces s'assemblent.
  > Réponse attendue : un schéma textuel des modules et de leurs dépendances, puis les 5 points
  > les plus importants à connaître avant d'y toucher.

- **Refactoring sur plusieurs fichiers**
  > Confie à Claude le refactoring de `facturation.py` et `facturation_pdf.py` pour séparer le calcul
  > de la mise en page. Mode `acceptEdits`. Réponse attendue : la liste des changements et pourquoi.

- **Débogage difficile**
  > Je bloque depuis deux essais sur ce bug. Demande à Claude de trouver la cause.
  > Contexte : à la connexion, l'appli lève `KeyError: 'token'` (trace ci-dessous). Fichiers :
  > `auth/session.py`, `auth/client.py`. Réponse attendue : cause probable et correctif proposé.

- **Expliquer un algorithme**
  > Écris le contenu de `calcul_score.py` dans `analyse/a_expliquer.py`, puis demande à Claude
  > d'expliquer l'algorithme pas à pas et de signaler les cas limites non gérés.

- **Revue avant publication**
  > Demande à Claude de relire `api/routes.py` et de lister les problèmes de sécurité et de
  > robustesse, classés du plus grave au plus bénin, avec pour chacun une correction concrète.

Pour les tâches de rétro-ingénierie (Ghidra, x64dbg), voir la section suivante.

### Lire une réponse

Chaque réponse se termine par une ligne de détails :

```
[session_id : 3f2a… (pour continuer_avec_claude) | cout : 0.0842 USD | duree : 47 s]
```

- `session_id` sert à poser une question de suite avec `continuer_avec_claude`.
- Une réponse qui commence par `ECHEC :` signale un problème (dossier refusé, Claude non connecté…) :
  voir le [Dépannage](depannage.md).

### Tâches longues

- Si Claude n'a pas fini avant l'attente max, `confier_a_claude` répond :
  `Claude n'a pas fini dans le delai d'attente (900 s), mais il continue de travailler. Tache numero : 20261207-143012-a1b2.`
  Il ne faut **pas** relancer la tâche : il suffit de demander plus tard `etat_tache_claude("20261207-143012-a1b2")`.
- Pour une tâche dont on sait qu'elle sera longue (plus de 10 minutes), `lancer_tache_claude` rend
  la main immédiatement.
- Une tâche continue même si OpenCode est fermé. Elle est arrêtée d'office au-delà de la durée
  maximale (`delai_max_tache`, 6 heures par défaut).
- Une tâche lancée par erreur s'arrête avec `annuler_tache_claude(numero)`.

### Suivre les coûts

- Chaque résultat affiche son coût en dollars, tel que le rapporte Claude Code.
- `lister_taches_claude` donne le cumul du jour, des 30 derniers jours et le total.
- Le journal complet est dans `taches_claude\journal.jsonl` (une ligne par tâche terminée).
- Pour limiter les coûts : baisser **Étapes max**, choisir `haiku` par défaut, et garder des consignes
  précises.

## 6. Exemples : Ghidra et x64dbg

> **Cadre d'utilisation.** Ces exemples visent l'analyse de binaires que vous avez le droit
> d'étudier : votre propre code, un logiciel dont la licence autorise la rétro-ingénierie, un
> exercice CTF ou une mission de sécurité autorisée. Contourner la protection ou la licence d'un
> logiciel commercial n'entre pas dans ce cadre.

Claude ne voit ni la conversation d'OpenCode ni les outils branchés sur OpenCode. Deux façons de
lui faire analyser un binaire :

### Méthode simple : passer par un fichier

Le modèle local récupère les données avec ses propres outils, les écrit dans un fichier du projet,
puis donne le chemin à Claude.

**Ghidra** — exemple de demande au modèle local :

> Récupère avec Ghidra le code décompilé de `FUN_00401000` et des fonctions qu'elle appelle, écris-le
> dans `analyse/fonction_401000.c`, puis demande à Claude d'expliquer l'algorithme (entrées, sorties,
> constantes remarquables) et de proposer des noms de fonctions et de variables.

**x64dbg** — exemple :

> Pose un point d'arrêt sur l'appel à `CryptDecrypt`, puis écris dans `analyse/trace_dechiffrement.txt`
> les registres, la pile et les 256 octets pointés par le tampon à chaque arrêt (5 passages).
> Demande ensuite à Claude d'identifier l'algorithme et la clé probable à partir de cette trace.

Cette méthode fonctionne en mode `plan` : Claude n'a besoin que de lire le fichier.

### Méthode avancée : brancher Ghidra ou x64dbg directement sur Claude Code

Claude Code peut lui-même utiliser un serveur MCP Ghidra ou x64dbg, et interroger le binaire sans
passer par le modèle local :

1. Déclarer le serveur MCP dans le fichier `.mcp.json` du projet (dossier de travail), selon la
   documentation de ce serveur. Exemple de structure :

   ```json
   {
     "mcpServers": {
       "ghidra": { "command": "chemin\\vers\\serveur-ghidra.exe", "args": [] }
     }
   }
   ```
2. Dans la fenêtre de configuration, ajouter `mcp__ghidra__*` (ou `mcp__x64dbg__*`) dans
   **Autres (virgules)**, puis **Enregistrer**.
3. La consigne peut alors être simplement : « Analyse la fonction à l'adresse 0x401000 avec Ghidra
   et explique ce qu'elle fait. »

Cette méthode est plus puissante (Claude explore lui-même le binaire) mais consomme plus d'étapes.

## 7. Désinstaller

Trois possibilités :

- **Applications installées** de Windows, ou **Désinstaller Bridge-Open-Claude** dans le menu Démarrer :
  retire le pont d'OpenCode et les règles des `AGENTS.md`, supprime le programme, et propose de
  supprimer aussi l'historique des tâches et les réglages (par défaut : on les garde, pour une
  réinstallation).
- Bouton **Désinstaller…** de la fenêtre de configuration : même retrait d'OpenCode et des `AGENTS.md`,
  **sans** supprimer le programme.
  - **Oui** = retirer et supprimer l'historique des tâches et les réglages ;
  - **Non** = retirer en gardant l'historique et les réglages ;
  - **Annuler** = ne rien faire.
- En ligne de commande : `bridge-open-claude.exe --desinstaller --silencieux [--supprimer-donnees]`.

Avant chaque modification d'`opencode.json`, une sauvegarde `.bak` est faite.

> **Attention :** la désinstallation par Windows ferme de force toutes les copies du pont. Une tâche
> Claude en cours à ce moment-là est arrêtée.
