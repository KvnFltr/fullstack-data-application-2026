# Review de la verticale `reservations`

| Point de contrôle | OK / KO | Ce que j'ai corrigé |
|---|---|---|
| Aucun SQL ni requête SQLAlchemy dans le router | OK | - |
| Aucune `HTTPException` dans le service | OK | Les erreurs métier utilisent les exceptions partagées. |
| Aucun `commit()` dans le repository | OK | - |
| `response_model` sur les 4 routes | OK | Les quatre routes attendues déclarent leur schéma de réponse. |
| Schéma de lecture construit depuis l'objet SQLAlchemy, sans champ interne | OK | `ReservationRead` utilise `from_attributes` et ne renvoie pas `borrower_id`. |
| La requête de chevauchement couvre les cinq cas, y compris l'englobant | OK | Elle détecte un conflit si le début existant précède la fin demandée et si sa fin suit le début demandé. |
| Pas de f-string dans une requête SQL | OK | Les valeurs sont liées par SQLAlchemy. |
| Pas de N+1 sur `GET /reservations` si la relation `item` est chargée | OK | La réponse ne charge ni ne sérialise la relation `item`. |
| Migration relue, `downgrade()` testé | OK | Le modèle de réservation n'a pas nécessité de migration supplémentaire. |
| Aucune dépendance ajoutée sans justification | OK | Aucune dépendance ajoutée pour cette verticale. |
