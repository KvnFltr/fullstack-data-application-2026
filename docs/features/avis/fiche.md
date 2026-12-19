# Fiche feature — avis sur les prêts terminés

**Statut** : validée
**Auteurs** : groupe GearShare (membres à renseigner)
**Date** : 2026-12-19

## 1. Le problème

Les emprunteurs hésitent à emprunter du matériel à une personne inconnue : six utilisateurs sur
dix l'ont déclaré lors d'une enquête. Les prêteurs regrettent de ne pas pouvoir construire une
réputation à partir des prêts qu'ils ont honorés.

## 2. L'hypothèse et la métrique

> Si les emprunteurs voient la réputation d'un prêteur et peuvent partager leur expérience après
> un prêt terminé, ils hésiteront moins à emprunter à une personne qu'ils ne connaissent pas.

- **Métrique** : comparer à la valeur de référence de 6/10 la part des utilisateurs qui déclarent
  hésiter à emprunter à une personne inconnue, en leur présentant les annonces avec leur note et
  leur nombre d'avis.

## 3. Les utilisateurs concernés

- **Prêteur** : confirme qu'un prêt est terminé et construit sa réputation.
- **Emprunteur** : évalue son expérience après le retour du matériel et consulte la réputation
  avant d'emprunter.
- **Visiteur** : compare les annonces à partir des évaluations disponibles.

## 4. User stories et critères d'acceptation

### US-01 — Clôturer un prêt (REQ-001)

En tant que prêteur, je veux clôturer un prêt après le retour du matériel afin qu'il puisse être
évalué.

```text
AC-01.1  Given une réservation active pour mon matériel
         When  je confirme la fin du prêt
         Then  la réservation devient terminée

AC-01.2  Given une personne non connectée
         When  elle tente de clôturer un prêt
         Then  la clôture est refusée

AC-01.3  Given une réservation appartenant à un autre prêteur
         When  je tente de la clôturer
         Then  la clôture est refusée

AC-01.4  Given une réservation annulée ou déjà terminée
         When  le prêteur tente de la clôturer
         Then  la réservation reste inchangée et l'opération est refusée

AC-01.5  Given une réservation inexistante
         When  je tente de la clôturer
         Then  la ressource est indiquée comme absente
```

### US-02 — Déposer un avis (REQ-002)

En tant qu'emprunteur, je veux noter un prêt terminé et ajouter un commentaire facultatif afin de
partager mon expérience avec les futurs emprunteurs.

```text
AC-02.1  Given un prêt terminé dont je suis l'emprunteur
         When  je dépose une note entière de 1 à 5 et un commentaire facultatif
         Then  un avis est enregistré pour ce prêt

AC-02.2  Given une personne non connectée
         When  elle tente de déposer un avis
         Then  l'avis est refusé

AC-02.3  Given un prêt terminé dont je ne suis pas l'emprunteur
         When  je tente de déposer un avis
         Then  l'avis est refusé

AC-02.4  Given un prêt actif ou annulé
         When  son emprunteur tente de déposer un avis
         Then  l'avis est refusé

AC-02.5  Given un prêt qui possède déjà un avis
         When  son emprunteur tente d'en déposer un autre
         Then  le nouvel avis est refusé et le premier reste inchangé

AC-02.6  Given une note inférieure à 1, supérieure à 5 ou non entière
         When  un avis est soumis
         Then  la donnée est refusée

AC-02.7  Given une réservation inexistante
         When  un avis lui est soumis
         Then  la ressource est indiquée comme absente
```

### US-03 — Consulter la réputation d'un prêteur (REQ-003)

En tant qu'emprunteur, je veux voir la note moyenne et le nombre d'avis d'une annonce afin de
comparer les prêteurs avant de réserver.

```text
AC-03.1  Given une annonce avec des avis
         When  je consulte la liste ou le détail des annonces
         Then  la note moyenne et le nombre d'avis reflètent les avis enregistrés

AC-03.2  Given une annonce sans avis
         When  je consulte la liste ou le détail des annonces
         Then  aucune note moyenne n'est affichée et le nombre d'avis vaut zéro
```

## 5. Hors périmètre

- Noter l'emprunteur ou permettre au prêteur de répondre à un avis.
- Modifier ou supprimer un avis après son dépôt.
- Modérer ou signaler des avis.
- Terminer automatiquement un prêt à partir de ses dates.
- Afficher une liste détaillée des commentaires ou une page de profil de réputation.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Ajouter `avis`, une référence unique par réservation et une contrainte de note entre 1 et 5. Migration réversible. |
| Modèle métier (règles, où elles sont vérifiées) | La clôture est réservée au propriétaire du matériel et à une réservation active. L'avis est réservé à l'emprunteur d'un prêt terminé. |
| API (routes, codes de statut) | Étendre la mise à jour des réservations pour la clôture et créer un avis lié à une réservation. |
| Autorisation (qui a le droit de quoi) | Le propriétaire clôture ; seul l'emprunteur dépose l'unique avis. |
| Frontend (écrans, formulaires) | Ajouter les actions de clôture et de dépôt d'avis sur le détail d'une annonce, et afficher moyenne et nombre d'avis sur la liste et le détail. |
| Prérequis absents de l'existant | Le statut `terminee` existe déjà dans le modèle et la contrainte SQL, mais aucune route/service ne clôture un prêt. Les avis n'ont pas encore de table, de règles ni d'affichage. |

### 6.2. Risques

- **Sécurité** : vérifier les rôles dans les services à partir de l'utilisateur authentifié, jamais depuis les données du formulaire.
- **Données existantes** : la migration ajoute une table et ne transforme pas les réservations existantes.
- **Performance** : calculer la moyenne et le nombre à la lecture sans multiplier les requêtes par annonce.
- **Concurrence** : la contrainte unique sur la réservation doit empêcher deux avis même si deux requêtes arrivent simultanément.

### 6.3. Taille estimée

**M** — la clôture réutilise le statut existant, mais l'avis touche la base, les règles métier,
l'API, les tests et les vues d'annonces.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Comment terminer un prêt ? | Clôture explicite par le prêteur | Fin automatique à la date prévue | Clôture explicite retenue, confirmée par le demandeur : elle vérifie le retour réel du matériel plutôt que de supposer qu'il a eu lieu. |
| Qui peut laisser un avis et le modifier ? | Emprunteur seulement, un avis immuable par prêt | Plusieurs avis ou avis modifiables | Choix du TP confirmé par le demandeur : une seule évaluation après le prêt garde un historique simple et évite les changements a posteriori. |
| Comment calculer la réputation ? | Calculer moyenne et nombre à la lecture | Stocker et mettre à jour des compteurs | Calcul à la lecture, conformément au TP : la valeur reste cohérente avec les avis enregistrés sans synchronisation supplémentaire. |

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02 et US-03, avec une note entière de 1 à 5, un commentaire facultatif,
  un seul avis immuable par prêt et une réputation calculée à la lecture.
- **V2** : évaluation de l'emprunteur par le prêteur, après nouvelle fiche et décision sur les
  autorisations et l'unicité.
- **Plus tard / backlog** : modération et affichage détaillé des commentaires, après validation
  de leur besoin.

## 9. Questions ouvertes

- Aucune question produit bloquante pour le MVP.
- Les membres du groupe restent à renseigner dans la liste des auteurs.
