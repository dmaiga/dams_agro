# Feuille de route

> Profil : tous. Régime : vivant. Seul document avec des cases à cocher.

Constats et détails : [audit du 18/12/2026](audits/AUDIT_2026-12-18.md). Décisions : [JOURNAL_DECISIONS.md](JOURNAL_DECISIONS.md).

## En cours
Rien : travail reporté par le propriétaire au-delà du 18/12/2026.

## Ensuite

Pont n°1 — cession informative (prochain) :
- [ ] `dams` : lots du fournisseur interne « Champ DAMS » hors dettes, lots à payer, factures attendues et alertes d'échéance ; prix de cession gardé pour la marge
- [ ] `dams` : KPI Direction, valeur cédée affichée à part et non additionnée au chiffre d'affaires du champ
- [ ] `dams` : le gestionnaire de stock saisit la quantité réellement arrivée sur un lot cédé
- [ ] Annuler une cession et la renvoyer
- [ ] Bouton « Renvoyer » pour une cession en échec, message d'erreur lisible dans la liste
- [ ] Même règle de prix de cession des deux côtés
- [ ] `APP_CESSIONS.md` et contrats de `dams` (`docs/api/`) réalignés ; mention « dépôt figé » retirée dans `dams`

Défauts à corriger :
- [ ] `/api/dashboard/` compte deux fois les opérations corrigées
- [ ] Répartition de la production entre agents impossible pour le responsable financier
- [ ] `production_est_equilibree` lit un attribut inexistant
- [ ] `stock_restant` ignore les quantités offertes
- [ ] Vues `finance` sans contrôle de rôle ; `production_update` sans contrôle du propriétaire
- [ ] Endpoints `/api/` en lecture sans authentification
- [ ] Tests sur `finance`, `cultures`, `engagements`, `rapports`, `users`

Ponts suivants :
- [ ] Besoins du champ payés par la distribution sans remboursement : décider du sort des engagements et remboursements existants, des deux côtés
- [ ] Vente au champ rattachée à un produit, corrigeable ligne par ligne (quantité et prix, pas seulement le montant)
- [ ] Relier récoltes, produits vendables et cessions (un seul référentiel produit)

Documentation et socle :
- [ ] `APP_FINANCE.md` réaligné sur le code
- [ ] `APP_ENGAGEMENTS.md` : type des montants du dashboard
- [ ] `APP_*.md` : renvois vers `CLAUDE.md` et `rules/ARCHITECTURE.md` à corriger
- [ ] `requirements.txt` en UTF-8 et sur Django 5.2
- [ ] `SECRET_KEY` obligatoire hors développement ; base de production à décider (SQLite ou PostgreSQL)
- [ ] Paramètres du projet à renseigner dans [CONVENTIONS](../rules/CONVENTIONS.md) : type, criticité, hébergement, supervision

## Reporté
Toute la feuille de route ci-dessus : le propriétaire ne la lance pas le 18/12/2026.
