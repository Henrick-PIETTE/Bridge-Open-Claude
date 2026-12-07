# Publier une nouvelle version

Procédure pour le mainteneur : de la modification du numéro de version jusqu'à la publication du
setup sur GitHub. Le dépôt n'a pas de remote git : la publication se fait à la main, à partir d'un
dossier préparé par `outils\preparer_github.ps1`.

## Prérequis

- Python 3.14 (lanceur `py`), utilisé par `build.ps1` pour créer `.venv`.
- [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`winget install JRSoftware.InnoSetup`).
- Claude Code connecté et OpenCode, pour les essais réels.

## 1. Préparer la version

1. Choisir le numéro selon [SemVer](https://semver.org/lang/fr/) : correctif `x.y.Z`, nouveauté
   compatible `x.Y.0`, changement incompatible (réglages, outils MCP) `X.0.0`.
2. Modifier `__version__` dans `pont_claude/__init__.py`. Ce numéro est repris par les propriétés
   des exe, le nom du setup et les pages HTML de la documentation.
3. Dans `CHANGELOG.md`, ajouter une section `## [x.y.z] - AAAA-MM-JJ` (Ajouté / Modifié / Corrigé /
   Sécurité). Elle sert aussi de texte pour la release GitHub.
4. Mettre à jour la documentation si un réglage, un outil, un message ou un comportement a changé
   (`docs/`, `README.md`). Si les règles de délégation changent : modifier `agents_md.REGLES` **et**
   `AGENTS.md` (un test vérifie qu'ils sont identiques).
5. Si une dépendance change : mettre à jour `requirements-lock.txt` (versions figées).

## 2. Compiler

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

Étapes : `.venv` et dépendances figées → tests (`pytest`, avec un faux Claude, gratuit) → deux exe
(PyInstaller) → pages HTML des guides dans `dist\bridge-open-claude\docs\` → setup
`dist\BridgeOpenClaude-Setup-x.y.z.exe`.

La compilation s'arrête si un test échoue. Options : `-SansTests`, `-SansInstallateur`.

Points de vigilance :

- `bridge.toml` n'est **jamais** livré dans le setup (exclu dans `installer.iss`) ; celui de `dist\`
  est conservé d'une compilation à l'autre pour les essais.
- `installer.iss` doit rester en **UTF-8 avec BOM** (sinon les accents du setup sont abîmés).

## 3. Vérifier

1. Diagnostic de l'exe compilé, avec un vrai appel (modèle `haiku`, quelques centimes) :
   ```powershell
   dist\bridge-open-claude\bridge-open-claude.exe --test --reel
   ```
2. Essai de bout en bout par le protocole MCP :
   ```powershell
   .venv\Scripts\python outils\essai_mcp.py --exe dist\bridge-open-claude\bridge-open-claude.exe --reel
   ```
3. Cycle complet du setup, de préférence sur un compte Windows de test ou une machine virtuelle
   (pour ne pas toucher à sa propre config OpenCode) :
   setup → fenêtre de configuration → **Enregistrer** → **Tester** → une délégation réelle depuis
   OpenCode → désinstallation. Vérifier ensuite que l'entrée du pont a disparu d'`opencode.json`
   et que les règles ont disparu d'`AGENTS.md`.
4. Mise à jour : installer la version précédente, puis la nouvelle par-dessus ; vérifier que
   `bridge.toml` et `taches_claude\` sont conservés.
5. Ouvrir les guides depuis le menu Démarrer et vérifier quelques liens.

## 4. Enregistrer dans git

```powershell
git add -A
git commit -m "Version x.y.z"
git tag -a vx.y.z -m "Version x.y.z"
```

## 5. Préparer le dossier pour GitHub

```powershell
powershell -ExecutionPolicy Bypass -File outils\preparer_github.ps1
```

Le script crée `..\Bridge-Open-Claude-GitHub\` (à côté du dépôt), avec :

- `depot\` : les fichiers du dépôt à déposer sur GitHub (fichiers suivis par git et nouveaux fichiers
  non ignorés) ;
  - sans `CLAUDE.md` (notes de travail internes) ;
  - `bridge.toml` et `opencode.json` (réglages de développement) sont remplacés par des versions
    d'exemple, sans chemin personnel ;
- `release\` : le setup, son empreinte SHA-256 et les notes de version extraites de `CHANGELOG.md`.

Le script signale toute trace restante du nom d'utilisateur Windows ou du chemin local du dépôt.
Relire ces avertissements avant de publier.

Option : `-Destination <dossier>` pour choisir un autre emplacement.

## 6. Publier sur GitHub (à la main)

1. **Fichiers** : sur la page du dépôt GitHub, **Add file → Upload files**, puis glisser le
   *contenu* de `depot\` (pas le dossier lui-même). Message de commit : `Version x.y.z`.
   - Les fichiers commençant par un point (`.gitignore`) sont parfois ignorés par le glisser-déposer :
     vérifier qu'ils apparaissent bien, sinon les ajouter à part.
2. **Release** : **Releases → Draft a new release** :
   - tag : `vx.y.z` (créé sur la branche principale) ;
   - titre : `Bridge-Open-Claude x.y.z` ;
   - description : contenu de `release\notes-de-version.md` ;
   - fichiers joints : `BridgeOpenClaude-Setup-x.y.z.exe` et `BridgeOpenClaude-Setup-x.y.z.exe.sha256.txt`.
3. Vérifier la page de la release : le lien de téléchargement, l'empreinte, et l'affichage du
   README et des guides (tableaux, liens internes).

L'empreinte SHA-256 permet aux utilisateurs de vérifier le setup téléchargé, d'autant plus utile
que l'exécutable n'est pas signé :

```powershell
Get-FileHash .\BridgeOpenClaude-Setup-x.y.z.exe -Algorithm SHA256
```

## Annexe : signature du code

Le setup et les exe ne sont pas signés, ce qui provoque l'avertissement SmartScreen et parfois des
alertes d'antivirus. Une signature nécessite un certificat de signature de code (payant), puis un
passage de `signtool sign` sur les deux exe avant Inno Setup, et sur le setup après. Non prévu pour
l'instant.
