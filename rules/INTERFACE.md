# Interface DAMS Agro

> Profil : Architecte applicatif. Régime : vivant (mis à jour dans le même commit que l'écran ou le style concerné).

Valeurs et choix d'interface propres à DAMS Agro. Règles générales : skill regles-ui. Gabarit, menu, scripts et pièces communes : [interface/APP_INTERFACE.md](../interface/APP_INTERFACE.md), qui reste leur source.

## Choix de départ
- Public et appareil d'abord : responsables financier et technique, sur téléphone d'abord (PWA), menu latéral sur ordinateur.
- Stack d'interface : gabarits Django ; Tailwind 3 et DaisyUI 4 construits dans `theme/` (`npm run build`, résultat versionné dans `interface/static/theme/`), police et icônes servies en local.
- Fiches du skill qui s'appliquent : tailwind-daisyui, django, pwa, responsive, accessibilite.
- Écrans de référence (maquettes) : `docs/design/maquette/`.

## Valeurs
Les mêmes que dams : mêmes noms et mêmes valeurs, déclarés dans `theme/tailwind.config.js` (`colors`). Une couleur s'écrit par son nom dans un gabarit (`text-neutre`, `border-bordure`, `bg-danger-fond`), jamais en valeur (`text-[#4a6372]`).

| Nom | Valeur | Sens |
|---|---|---|
| `texte` | #12303d | texte courant |
| `neutre`, `neutre-fond` | #4a6372, #eaeef0 | texte secondaire, le reste |
| `fond`, `surface`, `fond-operations` | #e3ecef, #fbfcfd, #d8eaec | fonds |
| `carte`, `survol` | #eaf3f6, #f3f8fa | en-tête de tableau, survol |
| `bordure`, `bordure-douce`, `bordure-champ` | #c2d8e0, #cfe3ea, #6f8f9d | bordures, séparateurs, champs |
| `action`, `action-fond` | #005a7d, #e3eef2 | bleu d'action sur fond clair |
| `action-plein`, `action-plein-survol` | #0075a1, #086086 | bouton principal |
| `ok`, `ok-fond`, `ok-bordure` | #1f7a4d, #e3f3ea, #a7d7b6 | conforme |
| `alerte`, `alerte-fond`, `alerte-bordure` | #a64400, #fce3cc, #f3b98f | à vérifier |
| `danger`, `danger-fond` | #b3261e, #fbe4e1 | écart, danger |

- Police : Hanken Grotesk, servie en local.
- Seuils d'écran : ceux de Tailwind (`md` 768 px pour le menu latéral).
- Objectif de performance, niveau d'accessibilité : minimum du skill regles-ui.

## Écarts au skill
- Page de connexion : elle affiche ses messages elle-même, n'ayant pas de gabarit parent. (2026-12-23)
- Ancien gabarit Bootstrap `users/templates/base.html` (Bootstrap et Font Awesome par CDN, `transition: all`, classe composée) : il ne sert plus qu'aux pages des cultures et des engagements, hors du périmètre ; il disparaît avec elles. (2026-12-23)
