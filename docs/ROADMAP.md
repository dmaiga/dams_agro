# Feuille de route

> Profil : tous. Régime : vivant. Seul document avec des cases à cocher.

Constats et détails : [audit du 18/12/2026](audits/AUDIT_2026-12-18.md). Décisions : [JOURNAL_DECISIONS.md](JOURNAL_DECISIONS.md).

Ordre de traitement : chaque étape se termine (code, tests, documentation des deux dépôts) avant la suivante. Une case « décision » se tranche avec le propriétaire avant de coder.

## En cours
Étape 2, opérations : code fait des deux côtés le 21/12/2026 (branches `feat/operations-etape2`, à fusionner). Étape 1 terminée et fusionnée. Prochaine : étape 3 (saisie sur téléphone, maquettes dans `docs/design/maquette/`).

## Étape 1 — Cession informative (relie les deux applications)
- [x] `dams` : lots de « Champ DAMS » (société du groupe) hors dettes, lots à payer, factures attendues et signaux ; paiement refusé ; prix gardé pour la marge
- [x] Même règle de prix de cession des deux côtés (`> 0`)
- [x] Décision : exception à la règle de `dams` « on ne touche pas à `analyse_champ` » pour ce seul point (21/12/2026)
- [x] `dams` : KPI Direction, valeur envoyée affichée à part, « pour information », non additionnée au chiffre d'affaires du champ
- [x] `dams_agro` : bouton « Renvoyer » pour un envoi en échec ; erreur écrite en clair dans la liste, aussi sur téléphone
- [x] `dams_agro` et `dams` : annuler un envoi (lot intact : retiré dans `dams` ; cession jamais reçue : annulée côté champ ; lot déjà servi : refus, la distribution corrige la quantité reçue)
- [x] Le gestionnaire de stock de `dams` est prévenu de chaque envoi et vérifie la quantité arrivée (décision du 21/12/2026)
- [x] `APP_CESSIONS.md` réaligné ; mention « dépôt figé, non modifiable » retirée de `dams` (`docs/api/README.md`, `rules/CONVENTIONS.md`, architecture)
- [x] Produit relié une fois pour toutes : correspondance « Produits du champ » dans `dams`, produit nouveau créé « à classer » (décision du 21/12/2026) ; le champ crée un nouveau produit depuis le formulaire d'envoi

## Étape 2 — Opérations simples à corriger (décision du 21/12/2026)
- [x] Données de production évaluées le 21/12/2026 (SQLite, 181 opérations, 3 corrections, aucune opération de stock ni engagement)
- [x] Opération n° 73 « Vente de maïs » : montant corrigé de 21 000 gardé avec la quantité 127, prix unitaire inconnu (décision du 21/12/2026)
- [x] Données : les transports n° 96 et n° 114 passent de revenus à dépenses (décision du 21/12/2026)
- [x] Une dépense se saisit par son montant, quantité et prix facultatifs (décision du 21/12/2026)
- [x] L'ajustement du solde n'est plus exposé à `dams` par l'API (décision du 21/12/2026) ; il reste dans l'admin Django, pour le seul superadministrateur
- [x] Une opération se modifie (quantité, prix, date, libellé), montant toujours recalculé, historique de chaque modification
- [x] Annulation avec motif, ligne gardée et barrée ; suppression de `corrects_operation`, `CorrectionForm`, `real_amount`
- [x] Migration : chaque correction existante reportée dans son opération d'origine et inscrite à l'historique
- [x] Totaux en simples sommes, identiques entre le web et `/api/dashboard/` (fin du double comptage)
- [x] Contrôle de rôle sur toutes les vues `finance` ; tests de `finance`

## Étape 3 — Saisie sur téléphone
- [ ] Décision : les superviseurs (gens du champ) saisissent-ils les ventes ?
- [ ] Un bouton « + » : Vente, Dépense, Achat ; peu de champs, date du jour par défaut, total affiché pendant la saisie
- [ ] Liste groupée par jour ; toucher une ligne pour l'ouvrir et la modifier
- [ ] Vente rattachée à un produit ; quantité vendue du produit calculée à partir des ventes, plus tapée à la main

## Étape 4 — Élaguer
- [ ] Décision : sort des engagements et remboursements existants (règle « pas de remboursement »), des deux côtés
- [ ] Un seul référentiel produit : récoltes, produits vendables et cessions reliés
- [ ] Revoir ou retirer : ajustement manuel du solde (`ParametreFinancier`), catégories « les deux » et « stock », répartition par agent (`ProductionAgent`)
- [ ] Défauts restants : `production_est_equilibree` (attribut inexistant), `stock_restant` sans les quantités offertes, répartition impossible pour le responsable financier, `production_update` sans contrôle du propriétaire

## Socle (en parallèle, au fil de l'eau)
- [ ] Endpoints `/api/` en lecture authentifiés par clé
- [ ] Tests sur `cultures`, `engagements`, `rapports`, `users`
- [ ] `APP_FINANCE.md` et `APP_ENGAGEMENTS.md` réalignés ; renvois des `APP_*.md` vers `CLAUDE.md` et `rules/` corrigés
- [ ] `requirements.txt` en UTF-8 et sur Django 5.2
- [ ] `SECRET_KEY` obligatoire hors développement ; base de production à décider (SQLite ou PostgreSQL)
- [ ] Paramètres du projet à renseigner dans [CONVENTIONS](../rules/CONVENTIONS.md) : type, criticité, hébergement, supervision

## Reporté
Rien.
