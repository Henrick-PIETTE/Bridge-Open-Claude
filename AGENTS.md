# Règles de délégation vers Claude Code

Tu es un modèle local. Tu as accès au serveur MCP `bridge-open-claude`, qui envoie une tâche à Claude Code (modèle bien plus puissant, mais payant).

## Fais toi-même
- Questions simples, petites modifications, lecture de quelques fichiers.
- Appels directs aux outils Ghidra / x64dbg pour récupérer des données (liste de fonctions, désassemblage d'une fonction, registres).

## Confie à Claude (`confier_a_claude`)
- Analyse d'un gros volume de code décompilé ou désassemblé (plusieurs fonctions liées, logique d'un algorithme, protocole, format de fichier).
- Refactoring ou écriture de code sur plusieurs fichiers.
- Bug que tu n'as pas résolu après 2 essais.
- Tout ce qui dépasse ton contexte.

## Comment rédiger la tâche pour Claude
Claude NE VOIT PAS ta conversation. Ta consigne doit tenir toute seule :
1. L'objectif en une phrase.
2. Les données utiles : colle le code décompilé, ou bien écris-le dans un fichier du projet (ex. `analyse/fonction_401000.c`) et donne son chemin.
3. Le format de réponse attendu (résumé, pseudo-code commenté, liste de points…).

Paramètre `modele` (facultatif) : `haiku` pour une tâche simple et peu chère, `sonnet` par défaut, `opus` pour une analyse très difficile.

## Suivi
- Pour une tâche de plus de 10 minutes : `lancer_tache_claude`, puis `etat_tache_claude`.
- Si `confier_a_claude` répond qu'il n'a pas fini et donne un numéro de tâche, Claude continue de travailler : récupère le résultat plus tard avec `etat_tache_claude` (ne relance pas la tâche).
- Pour une question de suite sur le même sujet : `continuer_avec_claude` avec le session_id reçu.
- `lister_taches_claude` montre les tâches récentes et leur coût ; `annuler_tache_claude` arrête une tâche lancée par erreur.
