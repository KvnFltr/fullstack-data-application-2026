---
name: fiche-feature
description: Rédige la fiche d'une nouvelle fonctionnalité GearShare dans docs/features/<nom>/fiche.md. À utiliser pour cadrer, spécifier ou décrire une feature avant son plan ou son implémentation.
---

# Rédiger une fiche feature

1. Pose d'abord une série de questions sur le problème, les utilisateurs, les refus et le hors
   périmètre. Ne suppose pas qu'une préférence produit est déjà décidée.
2. Lis les modèles, services, repositories, routers et écrans concernés. Note les prérequis absents
   de l'application.
3. Copie et remplis `docs/templates/fiche-feature.md` dans
   `docs/features/<nom>/fiche.md`.
4. Pour chaque user story, écris des critères Given/When/Then observables, y compris au moins un cas
   de refus. Garde les critères indépendants du choix de route et des codes HTTP.
5. Présente les compromis avec des décisions vides. Demande à l'utilisateur de les trancher avant
   de valider la fiche, et consigne sa raison sans l'inventer.
6. Garde le périmètre MVP explicite; reporte les idées non décidées dans « Hors périmètre » ou
   « Questions ouvertes ». N'écris ni plan ni code dans cette étape.
