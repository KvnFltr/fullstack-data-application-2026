# Choix d'application des migrations

Nous avons choisi un service Compose `migrate` dédié. Il applique `alembic upgrade head`
une fois que PostgreSQL est `healthy`, et le backend attend sa réussite avec
`service_completed_successfully`.

1. Au deuxième `docker compose up`, Alembic constate que la base est déjà à `head` et ne
   modifie rien ; le service `migrate` se termine quand même avec succès.
2. Si une migration échoue, `migrate` s'arrête avec un code non nul et l'erreur est visible dans
   ses logs. `docker compose ps -a` indique son échec et le backend ne démarre pas, car sa
   dépendance n'a pas terminé avec succès.
3. Dans un déploiement unique, une seule tâche `migrate` précède les instances backend. Si
   plusieurs déploiements indépendants lancent chacun leurs migrations en même temps, ils peuvent
   entrer en concurrence ; en production, la migration doit être une étape unique et coordonnée du
   déploiement.
4. Le rechargement `--reload` du backend ne relance pas le service `migrate`. Les modifications
   Python sont rechargées normalement ; une modification de schéma nécessite de relancer
   explicitement les migrations.

Cette séparation rend l'échec visible et empêche l'API de servir des requêtes avec un schéma
incomplet.
