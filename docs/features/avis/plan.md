# Plan d'implémentation — avis sur les prêts terminés

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 clôturer un prêt, US-02 déposer un avis, US-03
  consulter la réputation du prêteur.
- Hors plan : notation du prêteur par l'emprunteur, modification/suppression et modération des
  avis, fin automatique d'un prêt et affichage détaillé des commentaires.

## 2. Décisions retenues

- La clôture passe par `PATCH /reservations/{reservation_id}` avec `statut: "terminee"`.
- Le statut `terminee` est déjà accepté par le modèle et la contrainte de la migration initiale.
  Cette étape ne requiert donc pas de migration de statut.
- La création d'un avis passe par `POST /reservations/{reservation_id}/avis`. Le service vérifie
  l'emprunteur et le statut avant l'insertion.
- La table `avis` contient une note entière, un commentaire facultatif et une référence unique à
  la réservation. Une clé étrangère cascade avec la réservation ; les contraintes `avis_note_check`
  et `avis_reservation_key` sont nommées.
- Les valeurs de réputation sont calculées dans une lecture agrégée. Elles ne sont pas stockées.
- La réponse de réservation fournit l'identifiant de l'emprunteur et un indicateur d'avis déjà
  déposé afin que le frontend affiche les actions au bon utilisateur.
- Chaque étape est un commit séparé. Les migrations déjà appliquées ne seront pas modifiées.

## 3. Étapes

### Étape 1 — Clôturer un prêt par son propriétaire

- **Objectif** : permettre au propriétaire du matériel de terminer une réservation active, en
  conservant les protections d'authentification et de propriété.
- **Fichiers touchés** :
  - `backend/app/schemas/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_reservations.py`
- **Changements** :
  - Autoriser `terminee` dans la mise à jour et vérifier dans le service que seul le propriétaire
    peut terminer une réservation active.
  - Conserver la règle de séance 5 : l'emprunteur ou le propriétaire peut annuler une réservation
    active.
  - Refuser la clôture d'une réservation absente ou déjà annulée/terminée.
- **Tests à écrire** :
  - `test_ac_01_1_owner_closes_active_reservation` : le propriétaire termine une réservation.
  - `test_ac_01_2_anonymous_cannot_close_reservation` : une requête anonyme est refusée.
  - `test_ac_01_3_other_user_cannot_close_reservation` : un autre utilisateur est refusé.
  - `test_ac_01_4_only_active_reservations_can_be_closed` : annuler/terminer une réservation
    non active est refusé.
  - `test_ac_01_5_missing_reservation_cannot_be_closed` : une réservation absente est signalée.
- **Critères d'acceptation couverts** : AC-01.1 à AC-01.5.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -q -k "ac_01"
  ```

### Étape 2 — Persister et déposer un avis

- **Objectif** : créer une verticale de persistance et d'API garantissant l'unicité et les droits
  d'un avis.
- **Fichiers touchés** :
  - `backend/app/models/avis.py`
  - `backend/app/models/reservation.py`
  - `backend/app/models/__init__.py`
  - `backend/app/schemas/avis.py`
  - `backend/app/schemas/reservation.py`
  - `backend/app/repositories/avis.py`
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/avis.py`
  - `backend/app/routers/avis.py`
  - `backend/app/main.py`
  - `backend/alembic/env.py`
  - `backend/alembic/versions/<nouvelle_revision>_avis.py`
  - `backend/tests/test_avis.py`
- **Changements** :
  - Ajouter le modèle et la migration réversible de `avis`, avec clé étrangère vers la réservation,
    contrainte `UNIQUE` nommée sur `reservation_id` et contrainte `CHECK` nommée sur la note.
  - Valider une note entière de 1 à 5 et accepter un commentaire facultatif.
  - Créer l'avis uniquement si l'utilisateur est l'emprunteur d'une réservation terminée sans avis.
  - Retourner un conflit pour un état inéligible ou un doublon, y compris si la contrainte unique
    détecte une course concurrente.
  - Rendre dans les réservations l'identifiant de l'emprunteur et l'indicateur d'avis déposé pour
    l'affichage conditionnel, en préchargeant les avis pour éviter une requête par réservation.
- **Tests à écrire** :
  - `test_ac_02_1_borrower_reviews_completed_reservation` : l'emprunteur enregistre note et
    commentaire facultatif.
  - `test_ac_02_2_anonymous_cannot_review` : une requête anonyme est refusée.
  - `test_ac_02_3_non_borrower_cannot_review` : un autre utilisateur est refusé.
  - `test_ac_02_4_only_completed_reservations_can_be_reviewed` : une réservation active ou annulée
    est refusée.
  - `test_ac_02_5_review_cannot_be_duplicated` : le second avis est refusé et le premier conservé.
  - `test_ac_02_6_review_rating_must_be_integer_between_one_and_five` : notes hors bornes ou
    fractionnaires refusées.
  - `test_ac_02_7_missing_reservation_cannot_be_reviewed` : une réservation absente est signalée.
  - `test_avis_unique_reservation_constraint` et `test_avis_rating_check_constraint` : les
    contraintes SQL protègent aussi les écritures directes.
- **Critères d'acceptation couverts** : AC-02.1 à AC-02.7.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -q -k "ac_02 or avis_"
  ```

  Vérifier la montée et la descente de cette migration dans une base de test de migration dédiée,
  puis la remonter. Ne pas rétrograder la base de développement ni modifier la migration initiale.

### Étape 3 — Calculer la réputation à la lecture

- **Objectif** : exposer la moyenne et le nombre d'avis sur les lectures d'annonces, sans compteur
  dénormalisé.
- **Fichiers touchés** :
  - `backend/app/models/item.py`
  - `backend/app/schemas/item.py`
  - `backend/app/repositories/item.py`
  - `backend/app/services/item.py`
  - `backend/app/routers/items.py`
  - `backend/tests/test_items.py`
- **Changements** :
  - Ajouter les champs `average_rating` (nul si aucun avis) et `review_count` aux réponses item.
  - Produire l'agrégat pour la liste en une requête, puis pour le détail de l'annonce.
  - Ne pas modifier le modèle de propriétaire ni exposer le contenu détaillé des avis.
- **Tests à écrire** :
  - `test_ac_03_1_item_reputation_reflects_reviews_on_list_and_detail` : moyenne et nombre
    correspondent aux avis enregistrés sur les deux lectures.
  - `test_ac_03_2_item_without_reviews_has_no_average_and_zero_count` : une annonce sans avis
    n'affiche pas de moyenne et indique zéro avis.
- **Critères d'acceptation couverts** : AC-03.1 et AC-03.2.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -q -k "ac_03"
  ```

### Étape 4 — Intégrer la clôture, l'avis et la réputation au frontend

- **Objectif** : permettre le parcours complet des prêteurs et emprunteurs dans les vues existantes.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/templates/items/list.html`
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - Ajouter les appels API pour terminer une réservation et déposer un avis en passant le jeton
    reçu du cookie.
  - Lire l'utilisateur connecté avec `/auth/me`; n'afficher la clôture qu'au propriétaire et le
    formulaire d'avis qu'à l'emprunteur d'un prêt terminé sans avis.
  - Afficher la moyenne et le nombre sur la liste et le détail des annonces; indiquer l'absence
    d'avis sans inventer une note.
  - Garder les erreurs métier visibles dans la page et actualiser les informations après chaque
    action.
- **Tests à écrire** :
  - Recette navigateur : clôturer un prêt avec le compte prêteur, déposer un avis avec le compte
    emprunteur, puis vérifier moyenne et nombre sur la liste et le détail.
  - Vérifier qu'un second avis est refusé et que les actions ne sont pas proposées au mauvais rôle.
- **Critères d'acceptation couverts** : AC-01.1, AC-02.1, AC-02.5, AC-03.1 et AC-03.2.
- **Vérification** : démarrer l'application avec Docker Compose et jouer la recette du navigateur
  décrite à la section 6.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---:|
| AC-01.1 | `test_ac_01_1_owner_closes_active_reservation` | 1 |
| AC-01.2 | `test_ac_01_2_anonymous_cannot_close_reservation` | 1 |
| AC-01.3 | `test_ac_01_3_other_user_cannot_close_reservation` | 1 |
| AC-01.4 | `test_ac_01_4_only_active_reservations_can_be_closed` | 1 |
| AC-01.5 | `test_ac_01_5_missing_reservation_cannot_be_closed` | 1 |
| AC-02.1 | `test_ac_02_1_borrower_reviews_completed_reservation` | 2 |
| AC-02.2 | `test_ac_02_2_anonymous_cannot_review` | 2 |
| AC-02.3 | `test_ac_02_3_non_borrower_cannot_review` | 2 |
| AC-02.4 | `test_ac_02_4_only_completed_reservations_can_be_reviewed` | 2 |
| AC-02.5 | `test_ac_02_5_review_cannot_be_duplicated` | 2 |
| AC-02.6 | `test_ac_02_6_review_rating_must_be_integer_between_one_and_five` | 2 |
| AC-02.7 | `test_ac_02_7_missing_reservation_cannot_be_reviewed` | 2 |
| AC-03.1 | `test_ac_03_1_item_reputation_reflects_reviews_on_list_and_detail` | 3 |
| AC-03.2 | `test_ac_03_2_item_without_reviews_has_no_average_and_zero_count` | 3 |

## 5. Migration et retour arrière

- La migration `avis` est réversible : son `downgrade` supprime la table et ses contraintes.
- Elle n'altère aucune réservation existante. Les avis n'existent pas avant cette migration ; les
  avis créés après livraison seraient supprimés lors du rollback et doivent donc être sauvegardés
  avant toute rétrogradation en production.
- La migration initiale `c884865cb905_schema_initial.py` reste inchangée.

## 6. Recette manuelle

1. Connectez-vous avec un compte prêteur, ouvrez le détail d'un de ses prêts actifs et clôturez-le.
   Vérifiez que son statut devient terminé.
2. Connectez-vous avec le compte emprunteur de ce prêt et déposez une note entière entre 1 et 5
   avec ou sans commentaire.
3. Rechargez la liste et le détail de l'annonce : vérifiez la moyenne et le nombre d'avis.
4. Tentez de déposer un second avis : il est refusé et le premier reste inchangé.
5. Vérifiez qu'un utilisateur non propriétaire ne peut pas clôturer le prêt et qu'un utilisateur
   autre que l'emprunteur ne peut pas déposer d'avis.
