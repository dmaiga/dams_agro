# DAMS Agro (`dams_champs`)

Application Django interne de la société de production (le champ) : cultures et récoltes, finance du champ, rapports des superviseurs, engagements avec DAMS Distribution, cessions de produits à DAMS Distribution (`dams`, dépôt voisin).

## Où lire
- Règles : [rules/CONVENTIONS.md](rules/CONVENTIONS.md)
- Documentation : [README.md](README.md) (carte des documents, ne pas tout charger par défaut)
- Suivi : [docs/ROADMAP.md](docs/ROADMAP.md)
- Une app = un fichier `APP_<NOM>.md` à sa racine ; lire celui de l'app avant de la modifier.
- Dernier audit : [docs/audits/AUDIT_2026-12-18.md](docs/audits/AUDIT_2026-12-18.md)

## Incidents
Quand une erreur survient (outil, commande, environnement, règle non respectée), ajouter une ligne à docs/JOURNAL_INCIDENTS.md au moment où elle survient, pas en fin de session. Au démarrage, lire les règles actives en tête du journal. Le format est dans l'en-tête du journal.

## Documentation
Avant de modifier un document de docs/, lire son en-tête et appliquer son régime : journal (ajout seul), vivant (mis à jour avec le code), opérationnel (éditable), figé daté (jamais réécrit).
