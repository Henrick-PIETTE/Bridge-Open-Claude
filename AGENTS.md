# Règles de délégation vers Claude Code

Tu es un modèle local avec le serveur MCP `bridge-open-claude`, qui envoie une tâche à Claude Code (bien plus puissant, mais payant). Confie-lui ce qui dépasse ton contexte ou tes capacités.

## Fais toi-même
Questions simples, petites modifications, lecture de quelques fichiers, appels directs aux outils Ghidra/x64dbg pour récupérer des données (fonctions, désassemblage, registres).

## Confie à Claude (`confier_a_claude`)
Gros volume de code décompilé/désassemblé à analyser, refactoring ou écriture sur plusieurs fichiers, bug non résolu après 2 essais, tâche qui dépasse ton contexte.

## Rédiger la tâche
Claude ne voit pas ta conversation : la consigne doit tenir seule — (1) objectif en une phrase, (2) les données (colle le code, ou écris-le dans un fichier du projet et donne son chemin), (3) format de réponse attendu. `modele` : `haiku` (simple), `sonnet` (défaut), `opus` (très difficile).

## Suivi
- Tâche longue (>10 min) : `lancer_tache_claude`, puis `etat_tache_claude`.
- Si `confier_a_claude` renvoie un numéro sans résultat, Claude continue : récupère plus tard avec `etat_tache_claude` (ne relance pas).
- Suite sur le même sujet : `continuer_avec_claude` avec le session_id reçu.
- `lister_taches_claude` : tâches récentes et coûts ; `annuler_tache_claude` : arrêter une tâche.
