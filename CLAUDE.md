# DAMS Agro (`dams_champs`)

Application Django interne de la société de production (le champ) : finance du champ (ventes et dépenses), rapports des superviseurs, cessions de produits à DAMS Distribution (`dams`, dépôt voisin).

## Projet lié : DAMS Distribution
Les deux applications communiquent (cessions vers `dams`, lecture de l'API de ce dépôt par `dams`). Le dépôt `dams` se trouve dans `C:\projets\work\projet-antares\dams` (chemin relatif : `../dams`). Avant de modifier un contrat d'échange, lire son `CLAUDE.md` et `docs/api/README.md` pour garder les deux côtés cohérents.

## Où lire
- Règles générales : skill regles-code (avant de coder ou une opération Git), regles-ui (avant un écran), regles-docs (avant un document). Ce dépôt les précise dans [rules/CONVENTIONS.md](rules/CONVENTIONS.md), qui l'emporte en cas de conflit.
- Documentation : [README.md](README.md) (carte des documents, ne pas tout charger par défaut)
- Suivi : [docs/ROADMAP.md](docs/ROADMAP.md)
- Une app = un fichier `APP_<NOM>.md` à sa racine ; lire celui de l'app avant de la modifier.
- Dernier audit : [docs/audits/AUDIT_2026-12-18.md](docs/audits/AUDIT_2026-12-18.md)

## Incidents
Quand une erreur survient (outil, commande, environnement, règle non respectée), ajouter une ligne à docs/JOURNAL_INCIDENTS.md au moment où elle survient, pas en fin de session. Au démarrage, lire les règles actives en tête du journal. Le format est dans l'en-tête du journal.

## Documentation
Avant de modifier un document de docs/, lire son en-tête et appliquer son régime : journal (ajout seul), vivant (mis à jour avec le code), opérationnel (éditable), figé daté (jamais réécrit).
