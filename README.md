# DAMS Agro (`dams_champs`)

Application Django interne de la société de production (le champ) : cultures et récoltes, finance du champ, rapports des superviseurs, engagements avec DAMS Distribution, cessions de produits à DAMS Distribution.

## Installer et lancer
- Prérequis : Python 3.12 ou plus récent, dépendances de `requirements.txt` (fichier encodé en UTF-16 et figé sur Django 5.1, alors que le projet tourne en 5.2 : voir [docs/ROADMAP.md](docs/ROADMAP.md)).
- Configuration dans `.env` à la racine, à créer en copiant `.env.example` (modèle commenté) : `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DAMS_DISTRIBUTION_API_KEY`, `DAMS_DISTRIBUTION_CESSIONS_URL`, `DAMS_DISTRIBUTION_OUTBOUND_API_KEY`. Les deux clés doivent valoir celles du `.env` de `dams` (`DAMS_DISTRIBUTION_API_KEY` et `DAMS_CHAMPS_API_KEY`).
- Lancement local : `python manage.py migrate` puis `python manage.py runserver`.
- Tests : `python manage.py test`.
- Styles de l'interface téléphone : `cd theme`, `npm install` une fois, puis `npm run build` après un changement de classes dans un gabarit (le CSS construit est versionné ; le serveur n'a pas besoin de Node).

## Quel document ouvrir

| Tu veux | Ouvre |
|---|---|
| Savoir comment on code ici | [rules/CONVENTIONS.md](rules/CONVENTIONS.md) |
| Savoir ce qui reste à faire | [docs/ROADMAP.md](docs/ROADMAP.md) |
| Comprendre comment c'est construit | [docs/architecture/ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md) |
| Vérifier la sécurité, les sauvegardes | [docs/architecture/SECURITY.md](docs/architecture/SECURITY.md) |
| Retrouver pourquoi on a décidé X | [docs/JOURNAL_DECISIONS.md](docs/JOURNAL_DECISIONS.md) |
| Voir les erreurs déjà rencontrées | [docs/JOURNAL_INCIDENTS.md](docs/JOURNAL_INCIDENTS.md) |
| Lire un audit | [docs/audits/](docs/audits/) |
| Le détail d'une app | `APP_<NOM>.md` à la racine de l'app : [cessions](cessions/APP_CESSIONS.md), [cultures](cultures/APP_CULTURES.md), [engagements](engagements/APP_ENGAGEMENTS.md), [finance](finance/APP_FINANCE.md), [interface](interface/APP_INTERFACE.md), [rapports](rapports/APP_RAPPORTS.md), [users](users/APP_USER.md) |

## Correspondance avec le skill
- Arborescence du skill, niveau léger, avec un dossier `docs/audits/` en plus (rapports figés et datés).
- Les `APP_<NOM>.md` existants sont gardés à leur place et tiennent le rôle des documents de module.
- Les contrats d'API avec `dams` sont tenus dans le dépôt `dams` (`docs/api/`), pas recopiés ici.
