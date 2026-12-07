# Dépannage

Pour chaque problème : ce qu'il signifie, puis ce qu'il faut faire. Premier réflexe dans tous les
cas : **lancer le test** (bouton **Tester** de la fenêtre de configuration, ou
`bridge-open-claude.exe --test` dans un terminal).

## Sommaire

- [Lire le résultat du test](#lire-le-résultat-du-test)
- Installation et configuration
  - [Claude Code introuvable ou non connecté](#claude-code-introuvable-ou-non-connecté)
  - [OpenCode introuvable](#opencode-introuvable)
  - [opencode.json invalide](#opencodejson-invalide)
  - [bridge.toml invalide](#bridgetoml-invalide)
  - [Le pont déclaré dans un seul projet apparaît en échec](#le-pont-déclaré-dans-un-seul-projet-apparaît-en-échec)
  - [« No MCP servers configured »](#-no-mcp-servers-configured-)
  - [Alerte de l'antivirus ou de SmartScreen](#alerte-de-lantivirus-ou-de-smartscreen)
- Utilisation depuis OpenCode
  - [Le modèle local n'appelle jamais le pont](#le-modèle-local-nappelle-jamais-le-pont)
  - [L'appel d'outil est coupé par OpenCode (timeout)](#lappel-doutil-est-coupé-par-opencode-timeout)
  - [« Dossier non autorisé » ou « Modèle non autorisé »](#-dossier-non-autorisé--ou--modèle-non-autorisé-)
  - [Claude ne modifie aucun fichier](#claude-ne-modifie-aucun-fichier)
  - [Claude ne peut pas utiliser un outil](#claude-ne-peut-pas-utiliser-un-outil)
- Tâches
  - [Tâche bloquée ou très longue](#tâche-bloquée-ou-très-longue)
  - [« Claude Code s'est arrêté sans réponse »](#-claude-code-sest-arrêté-sans-réponse-)
  - [Une tâche s'arrête quand OpenCode se ferme](#une-tâche-sarrête-quand-opencode-se-ferme)
  - [Coûts plus élevés que prévu](#coûts-plus-élevés-que-prévu)
- [Revenir en arrière](#revenir-en-arrière)
- [Où trouver les informations utiles](#où-trouver-les-informations-utiles)

---

## Lire le résultat du test

Exemple de sortie de `bridge-open-claude.exe --test` :

```
[OK]    Reglages : C:\Users\<nom>\AppData\Local\Programs\BridgeOpenClaude\bridge.toml
[OK]    Dossier de travail : D:\Projets\MonAnalyse
[OK]    Claude Code installe : 2.1.40 (Claude Code) (C:\Users\<nom>\.local\bin\claude.exe)
[OK]    Claude Code connecte : claude.ai
[OK]    OpenCode installe : v2.4.0
[OK]    Pont declare dans OpenCode : C:\Users\<nom>\.config\opencode\opencode.json
[OK]    Chemin de l'exe dans OpenCode : C:\Users\<nom>\AppData\Local\Programs\BridgeOpenClaude\bridge-open-claude.exe
[OK]    Timeout OpenCode : 960000 ms (doit depasser delai_attente = 900000 ms)
[OK]    codemode coupe : ok
[OK]    Serveur MCP : 6 outils

Tout est pret.
```

`[OK]` = correct ; `[ATTN]` = à vérifier, sans bloquer ; `[ECHEC]` = à corriger.
En ligne de commande, le code de sortie vaut 1 s'il y a au moins un échec.

| Ligne | En cas d'échec |
|---|---|
| **Reglages** | `bridge.toml` est invalide : voir [bridge.toml invalide](#bridgetoml-invalide). Le test s'arrête là. |
| **Dossier de travail** | Le dossier n'existe pas (renommé, disque débranché) : en choisir un autre dans la fenêtre, puis **Enregistrer**. |
| **Claude Code installe / connecte** | Voir [Claude Code introuvable ou non connecté](#claude-code-introuvable-ou-non-connecté). |
| **OpenCode installe** (`[ATTN]`) | Voir [OpenCode introuvable](#opencode-introuvable). |
| **Pont declare dans OpenCode** | Le pont n'est pas dans la config globale d'OpenCode : cliquer sur **Enregistrer**. Si le pont a été déclaré dans un seul projet, voir [ce cas](#le-pont-déclaré-dans-un-seul-projet-apparaît-en-échec). |
| **Chemin de l'exe dans OpenCode** | L'exe a été déplacé ou réinstallé ailleurs : cliquer sur **Enregistrer** pour remettre le bon chemin. |
| **Timeout OpenCode** | Le `timeout` ne dépasse pas l'attente maximale : cliquer sur **Enregistrer** pour le recalculer. |
| **codemode coupe** | `codemode` est actif dans l'entrée du pont : cliquer sur **Enregistrer**. |
| **Config OpenCode lisible** | Voir [opencode.json invalide](#opencodejson-invalide). |
| **Serveur MCP** | Le pont ne démarre pas, ou n'expose pas les 6 outils attendus. Relancer le test ; si l'erreur persiste, réinstaller (et vérifier l'antivirus). |
| **Appel reel a Claude** (avec `--reel`) | Claude n'a pas répondu `PONT-OK` : le texte affiché donne la raison (non connecté, quota épuisé, réseau…). |

## Installation et configuration

### Claude Code introuvable ou non connecté

**Symptômes** : voyant **Claude Code** rouge ; `[ECHEC] Claude Code installe` ou
`[ECHEC] Claude Code connecte : lancez 'claude' puis /login` ; réponse
`ECHEC : Commande 'claude' introuvable…`.

**Que faire** :

1. Dans un terminal, vérifier que `claude --version` répond. Sinon, installer Claude Code.
2. Lancer `claude`, puis taper `/login` et suivre les instructions. Quitter, puis relancer le test.
3. Si `claude` fonctionne dans un terminal mais pas depuis le pont (PATH différent pour OpenCode),
   renseigner le chemin complet dans `bridge.toml` :
   `chemin_claude = 'C:\Users\<nom>\.local\bin\claude.exe'`
   (le chemin exact est donné par `where claude`).

### OpenCode introuvable

**Symptôme** : voyant **OpenCode** `introuvable` ; `[ATTN] OpenCode installe : commande 'opencode' introuvable dans le PATH`.

C'est seulement un avertissement : le pont peut tout de même être déclaré. Mais sans la version
d'OpenCode, le pont choisit le format de configuration 2.x par défaut. Si OpenCode est installé,
ajouter son dossier au PATH, puis rouvrir la fenêtre et cliquer sur **Enregistrer**.

### opencode.json invalide

**Symptômes** : message **Config OpenCode invalide** à l'enregistrement ;
`[ECHEC] Config OpenCode lisible : …opencode.json est invalide (ligne 12, colonne 5 : …)`.

Le fichier contient une erreur de syntaxe (virgule en trop ou manquante, accolade non fermée…).
Par sécurité, **le pont ne le modifie pas**.

**Que faire** : ouvrir le fichier indiqué, corriger la ligne signalée (elle est recopiée dans le
message), enregistrer, puis cliquer de nouveau sur **Enregistrer** dans la fenêtre. Les commentaires
`//` et `/* */` sont acceptés.

Si le fichier a été abîmé, une sauvegarde peut être restaurée : voir [Revenir en arrière](#revenir-en-arrière).

### bridge.toml invalide

**Symptômes** : `[ECHEC] Reglages : …bridge.toml : reglage inconnu 'max_etape'` (ou `fichier invalide`,
`doit etre un entier positif`, `mode_permission '…' invalide`, `bypassPermissions est refuse par le pont`) ;
depuis OpenCode, chaque outil répond `ECHEC : configuration du pont invalide : …`.

**Que faire** : corriger la ligne indiquée dans `bridge.toml` (voir les
[réglages valides](reglages.md#2-le-fichier-bridgetoml)), puis relancer OpenCode. On peut aussi
supprimer `bridge.toml`, rouvrir la fenêtre (valeurs par défaut) et cliquer sur **Enregistrer**.

### Le pont déclaré dans un seul projet apparaît en échec

Le test et le voyant **Pont dans OpenCode** vérifient uniquement la **configuration globale**
d'OpenCode. Si le pont a été déclaré avec **Un seul projet** (ou `--opencode-projet`), la ligne
`Pont declare dans OpenCode` est en échec alors que le pont fonctionne dans ce projet.
Pour vérifier ce cas, utiliser le pont depuis OpenCode dans le projet, par exemple en demandant
au modèle local d'appeler `lister_taches_claude`.

### « No MCP servers configured »

`opencode mcp list` (OpenCode 2.4) peut afficher ce message alors que le pont est bien déclaré et
fonctionne. Ne pas s'y fier : utiliser **Tester**, ou demander au modèle local d'appeler
`lister_taches_claude`.

### Alerte de l'antivirus ou de SmartScreen

Le setup et les exécutables ne sont **pas signés** numériquement, et ils sont produits avec
PyInstaller, que certains antivirus signalent par excès de prudence. De plus, le pont lance des
processus via WMI, ce qui peut aussi éveiller la méfiance d'un antivirus.

**Que faire** :

- SmartScreen (« Windows a protégé votre ordinateur ») : **Informations complémentaires**, puis
  **Exécuter quand même**, si le setup provient d'une source de confiance (page officielle des versions du projet).
- Antivirus : ajouter une exclusion pour le dossier `%LOCALAPPDATA%\Programs\BridgeOpenClaude`.
- En cas de doute, compiler soi-même le setup depuis les sources (voir le README).

## Utilisation depuis OpenCode

### Le modèle local n'appelle jamais le pont

**Causes possibles et solutions** :

1. **OpenCode n'a pas été relancé** après **Enregistrer** : le relancer (ou `opencode reload`).
2. **`codemode` actif** : le test affiche `codemode actif` ; cliquer sur **Enregistrer**.
3. **Pas de règles de délégation** : cocher **Ajouter les règles de délégation à l'AGENTS.md** pour le
   projet ouvert dans OpenCode, puis **Enregistrer**. Vérifier que l'`AGENTS.md` modifié est bien
   celui du dossier ouvert dans OpenCode.
4. **Modèle local trop petit** pour appeler des outils : demander explicitement
   « utilise l'outil confier_a_claude pour… », ou choisir un modèle local qui gère l'appel d'outils.

### L'appel d'outil est coupé par OpenCode (timeout)

**Symptôme** : OpenCode signale un dépassement de délai sur `confier_a_claude`.

Le `timeout` de l'entrée OpenCode est inférieur ou égal à l'attente maximale du pont (par exemple
après une modification de `delai_attente` à la main, ou de l'entrée OpenCode).

**Que faire** : cliquer sur **Enregistrer** dans la fenêtre pour recalculer le `timeout`, puis
relancer OpenCode. La tâche coupée n'est pas perdue : Claude continue, et `lister_taches_claude`
donne son numéro.

### « Dossier non autorisé » ou « Modèle non autorisé »

**Symptômes** : `ECHEC : Dossier non autorise : … Dossiers permis (et leurs sous-dossiers) : …` ;
`ECHEC : Modele 'opus' non autorise. Choix possibles : …`.

Le modèle local a demandé un dossier ou un modèle hors des listes autorisées : c'est une protection
voulue.

**Que faire** : si la demande est légitime, ajouter le dossier dans **Autres dossiers permis**
(ou `dossiers_autorises`), ou le modèle dans `modeles_autorises` de `bridge.toml`, puis relancer OpenCode.

Autres messages proches : `Dossier introuvable` (le dossier n'existe pas), `Aucun dossier de travail`
(aucun dossier de travail réglé).

### Claude ne modifie aucun fichier

C'est le comportement du mode `plan` (par défaut) : Claude analyse et propose sans rien modifier.
Pour l'autoriser à écrire, choisir le mode `acceptEdits` dans la fenêtre, vérifier que `Edit` et
`Write` sont cochés, puis **Enregistrer** et relancer OpenCode.

### Claude ne peut pas utiliser un outil

Claude n'utilise sans demander que les outils de la liste **Outils autorisés**. En arrière-plan,
personne ne peut accepter une demande : l'outil est refusé (mode `dontAsk`) ou la tâche reste bloquée
(mode `manual`).

**Que faire** : cocher l'outil (par exemple `Bash`), ou l'ajouter dans **Autres (virgules)**
(`mcp__ghidra__*` pour un serveur MCP branché sur Claude Code), puis **Enregistrer**.

## Tâches

### Tâche bloquée ou très longue

1. `etat_tache_claude(numero)` indique depuis combien de minutes Claude travaille.
2. `lister_taches_claude` retrouve le numéro si on l'a perdu.
3. `annuler_tache_claude(numero)` arrête la tâche.
4. Si aucune tâche n'est attendue mais que des processus `claude.exe` tournent encore, les arrêter
   dans le Gestionnaire des tâches.

Causes fréquentes : mode `manual` (Claude attend une permission que personne ne peut donner : utiliser
un autre mode) ; consigne trop vaste (la découper) ; **Étapes max** élevé.

Garde-fou : une tâche est arrêtée d'office au-delà de `delai_max_tache` (6 heures par défaut). Elle
passe alors à l'état `arrete` avec le message `Tache arretee : depassement de … s.`

### « Claude Code s'est arrêté sans réponse »

**Symptôme** : `ECHEC : Claude Code s'est arrete sans reponse (code 1). …`

Le message reprend la fin des erreurs de Claude Code. Causes fréquentes : session Claude expirée
(relancer `claude` puis `/login`), quota atteint, problème réseau, modèle demandé indisponible pour
le compte.

Le détail complet est dans `taches_claude\<numero>.erreurs.txt`.

Une réponse vide ou `ECHEC : Erreur Claude (error_max_turns)` signifie en général que Claude a atteint
**Étapes max** avant de finir : augmenter cette valeur, ou découper la tâche.

### Une tâche s'arrête quand OpenCode se ferme

Normalement, les tâches sont lancées via WMI, hors de l'arbre de processus d'OpenCode, et survivent
à sa fermeture. Si WMI est indisponible (service arrêté, stratégie d'entreprise), le pont lance la
tâche directement : elle peut alors être arrêtée avec OpenCode.

**Vérifier** : dans `taches_claude\<numero>.json`, le champ `lancement` vaut `wmi` dans le cas normal,
`direct` ou `direct-breakaway` dans le cas de repli.

**Que faire** : vérifier que le service **Infrastructure de gestion Windows** (Winmgmt) est démarré.
À défaut, ne pas fermer OpenCode pendant une tâche.

À noter aussi : la désinstallation et la mise à jour arrêtent les copies du pont, et donc les tâches en cours.

### Coûts plus élevés que prévu

1. `lister_taches_claude` donne le cumul du jour et des 30 derniers jours, et le coût de chaque tâche.
2. Le détail par tâche (modèle, dossier, nombre d'étapes) est dans `taches_claude\journal.jsonl`.

Pour réduire les coûts :

- baisser **Étapes max** ;
- choisir `haiku` comme modèle par défaut, et retirer `opus` de `modeles_autorises` ;
- garder les règles de délégation dans `AGENTS.md`, pour que le modèle local ne délègue que les tâches lourdes ;
- donner à Claude des consignes précises et des fichiers ciblés plutôt qu'un projet entier.

Les coûts affichés sont ceux que rapporte Claude Code. Avec un abonnement Claude, ils indiquent
la consommation équivalente plutôt qu'une facturation directe.

## Revenir en arrière

- **opencode.json** : chaque modification est précédée d'une sauvegarde
  `opencode.json.bak-AAAAMMJJ-HHMMSS` dans le même dossier. Pour restaurer, fermer OpenCode, remplacer
  `opencode.json` par la sauvegarde choisie (en la renommant), puis relancer OpenCode.
- **AGENTS.md** : les règles se trouvent entre deux balises ; on peut supprimer ce bloc à la main,
  ou utiliser **Désinstaller…** dans la fenêtre.
- **Réglages** : supprimer `bridge.toml` remet les valeurs par défaut ; rouvrir la fenêtre et cliquer
  sur **Enregistrer** pour le recréer.
- **Tout retirer** : bouton **Désinstaller…** de la fenêtre, ou désinstallation par Windows.

## Où trouver les informations utiles

| Information | Emplacement |
|---|---|
| Réglages | `%LOCALAPPDATA%\Programs\BridgeOpenClaude\bridge.toml` |
| Historique des tâches | `%LOCALAPPDATA%\Programs\BridgeOpenClaude\taches_claude\` (détail dans [Réglages](reglages.md#7-le-dossier-taches_claude)) |
| Erreurs d'une tâche | `taches_claude\<numero>.erreurs.txt` |
| Journal des coûts | `taches_claude\journal.jsonl` |
| Fichiers modifiés par l'installation | `%LOCALAPPDATA%\BridgeOpenClaude\installation.json` |
| Configuration OpenCode globale | `%USERPROFILE%\.config\opencode\opencode.json` |
| Version du pont | `bridge-open-claude.exe --version`, ou titre de la fenêtre de configuration |

Pour signaler un problème, joindre la sortie de `bridge-open-claude.exe --test`, la version du pont,
et le cas échéant le fichier `<numero>.erreurs.txt` (en retirant les informations personnelles).
