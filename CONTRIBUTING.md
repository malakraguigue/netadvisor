# Règles de collaboration

## Branches
- main : version stable, mise à jour uniquement en fin de sprint (fusion de dev, avec un tag v0.1, v0.2, v1.0).
- dev : branche d'intégration. Toutes les pull requests visent dev.
- Une branche par ticket Jira, créée depuis dev : feature/SCRUM-<numéro>-<sujet court>
  Exemple : feature/SCRUM-25-connexion
- Pour une correction : fix/SCRUM-<numéro>-<sujet court>

## Commits
Message explicite qui commence par la clé du ticket.
Exemple : SCRUM-25 : ajout de la route POST /auth/login

## Pull requests
1. Pousser sa branche et ouvrir une pull request vers dev (jamais vers main).
2. Mettre la clé du ticket dans le titre.
3. Au moins un autre membre relit et approuve.
4. La CI doit passer avant la fusion.
5. Après la fusion, déplacer le ticket dans Jira.
