# Règles de collaboration

## Branches
- main : version stable. Personne ne pousse directement dessus.
- Une branche par ticket Jira : feature/SCRUM-<numéro>-<sujet court>
  Exemple : feature/SCRUM-25-connexion
- Pour une correction : fix/SCRUM-<numéro>-<sujet court>

## Commits
Message explicite qui commence par la clé du ticket.
Exemple : SCRUM-25 : ajout de la route POST /auth/login

## Pull requests
1. Pousser sa branche et ouvrir une pull request vers main.
2. Mettre la clé du ticket dans le titre.
3. Au moins un autre membre relit et approuve.
4. La CI doit passer avant la fusion.
5. Après la fusion, déplacer le ticket dans Jira.
