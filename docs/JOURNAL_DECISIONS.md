# Journal de décisions

> Profil : Architecte applicatif. Régime : journal (ajout seul, jamais réécrit).

Une entrée par décision : date, décision, raison en une ligne, renvoi vers l'ADR ou le document concerné. Une décision consignée après coup porte sa date réelle et la mention « consignée le » suivi de la date. Une décision renversée donne une nouvelle entrée, pas une modification de l'ancienne. Une décision qui engage l'architecture est remontée en ADR.

## Entrées

- **2026-12-18 — Documentation adoptée selon le skill projet-squelette (niveau léger).** `CLAUDE.md`, `rules/` et `docs/` sont versionnés (ils étaient exclus par `.gitignore`). Raison : les `APP_<NOM>.md` renvoyaient vers des documents absents du dépôt. Voir [README.md](../README.md).
- **2026-12-18 — La cession au champ → distribution est informative, pas une écriture comptable.** Le prix de cession est inscrit pour connaître la valeur, mais ne crée ni revenu côté champ ni dette côté distribution ; la distribution ne paie que le transport. Raison : les deux sociétés ont le même propriétaire (note vocale du propriétaire). Voir [audit](audits/AUDIT_2026-12-18.md).
- **2026-12-18 — La marge de la distribution sur un lot cédé est gardée** (prix de vente moins prix de cession), à titre indicatif. Raison : décision du propriétaire.
- **2026-12-18 — Une cession erronée se corrige de deux façons** : le champ annule la cession et la renvoie, ou le gestionnaire de stock de DAMS Distribution saisit la quantité réellement arrivée. Raison : décision du propriétaire.
- **2026-12-18 — Pas de remboursement entre le champ et la distribution** quand la distribution paie un besoin du champ. Règle énoncée par le propriétaire ; la façon de l'appliquer aux engagements existants reste à décider (voir [ROADMAP.md](ROADMAP.md)).
