# Review des migrations

## Migration initiale

La migration générée par Alembic crée les tables `users`, `items` et `reservations`, dans l'ordre
des dépendances. Elle contient les clés étrangères avec leurs actions `ON DELETE`, les contraintes
`CHECK` nommées, les index des clés étrangères et les valeurs par défaut côté serveur. Le
`downgrade()` supprime les index et les tables dans l'ordre inverse.

Le gestionnaire global traduit les exceptions métier en HTTP en un seul endroit ; les routes
restent ainsi concentrées sur la traduction entre l'API et le service.

## Exercice de renommage

Sur une base contenant deux items, l'autogénération a proposé d'ajouter `prix_jour` puis de
supprimer `tarif_jour`. Comme la nouvelle colonne est `NOT NULL` et n'a pas de valeur par défaut,
PostgreSQL refuserait l'ajout sur cette table déjà remplie ; une migration add/drop qui aboutirait
sans recopier les valeurs ferait perdre les tarifs existants.

Nous avons remplacé ces opérations par
`op.alter_column("items", "tarif_jour", new_column_name="prix_jour")`, avec l'opération inverse dans
`downgrade()`. Après application, les deux tarifs (`8.50` et `12.00`) étaient toujours présents.
La migration temporaire a ensuite été annulée et supprimée, et le modèle est revenu au nom
`tarif_jour`.

## Recherche du N+1

Avec 20 items appartenant à des propriétaires distincts, `GET /items?limit=50` exécutait 21
requêtes `SELECT` : une pour les items, puis une pour chaque propriétaire. La sérialisation du
champ `owner` de `ItemRead` déclenchait les chargements paresseux.

Après l'ajout de `selectinload(Item.owner)` dans le repository, le même appel exécutait 2
requêtes : une pour les items et une pour charger les propriétaires par lot.

## Modifications du frontend

La création d'un item envoie maintenant `owner_id=1`, car la clé étrangère est obligatoire dans le
nouveau contrat. La création d'une réservation envoie `borrower_id=1`, également requis par le
schéma en base. Ces deux identifiants sont provisoires et marqués `TODO séance 5`.

Le formulaire de réservation affiche aussi les erreurs `409` en plus des erreurs `422` : le
backend utilise `409` pour un item indisponible ou un créneau déjà pris.
