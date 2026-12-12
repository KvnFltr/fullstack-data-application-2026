# Cas de test du chevauchement

Les intervalles sont traités comme semi-ouverts : une réservation se termine à la date de fin,
qui peut être le jour de début de la suivante.

| Cas | Créneau existant | Créneau demandé | Attendu | Obtenu |
|---|---|---|---:|---:|
| Demande avant le créneau existant | 10–15 janvier 2027 | 5–10 janvier 2027 | 201 | 201 |
| Demande après le créneau existant | 10–15 janvier 2027 | 16–20 janvier 2027 | 201 | 201 |
| Chevauchement partiel au début | 10–15 janvier 2027 | 5–12 janvier 2027 | 409 | 409 |
| Chevauchement partiel à la fin | 10–15 janvier 2027 | 12–18 janvier 2027 | 409 | 409 |
| La demande englobe le créneau existant | 10–15 janvier 2027 | 5–20 janvier 2027 | 409 | 409 |
| Créneaux jointifs | 10–15 janvier 2027 | 15–20 janvier 2027 | 201 | 201 |
