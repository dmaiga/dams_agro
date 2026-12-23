# DAMS Agro (`dams_champs`)

Application Django interne de la société de production (le champ) : cultures et récoltes, finance du champ, rapports des superviseurs, engagements avec DAMS Distribution, cessions de produits à DAMS Distribution.

## Installer et lancer
- Prérequis : Python 3.12 ou plus récent, dans un environnement virtuel propre au projet : `python -m venv venv`, puis
  `venv\Scripts\pip install -r requirements-dev.txt` (l'application, `requirements.txt`, et l'outil de lint). Django
  suit la branche 5.2 LTS (`Django>=5.2,<5.3`) ; les autres paquets sont épinglés. Node seulement pour reconstruire le CSS (`theme/`, voir `interface/APP_INTERFACE.md`).
- Configuration dans `.env` à la racine, à créer en copiant `.env.example` (modèle commenté) : `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DAMS_DISTRIBUTION_API_KEY`, `DAMS_DISTRIBUTION_CESSIONS_URL`, `DAMS_DISTRIBUTION_OUTBOUND_API_KEY`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`. Sans `SECRET_KEY` (50 caractères au moins), l'application refuse de démarrer hors développement (`DEBUG=True`). Les deux clés doivent valoir celles du `.env` de `dams` (`DAMS_DISTRIBUTION_API_KEY` et `DAMS_CHAMPS_API_KEY`).
- Base : PostgreSQL (variables `DB_*` du `.env`, modèle dans `.env.example`) ; la créer une fois (`CREATE DATABASE dams_agro`), puis
  `python manage.py migrate`. Anciennes données SQLite : `python scripts/migrer_vers_postgresql.py` (vérifie la copie
  enregistrement par enregistrement). Sauvegarde : `python scripts/sauvegarder_base.py --verifier`.
- Lancement local : `python manage.py runserver 127.0.0.1:8001` (`dams` sur le port 8000).
- Tests : `python manage.py test` (sur PostgreSQL : le compte de la base doit pouvoir créer des bases de test).
- Contrôles avant commit et push : `python scripts/ci_locale.py` (lint, migrations, contrat de l'API, tests ; `--rapide` sans les tests). Activer les crochets une fois par poste : `git config core.hooksPath .githooks` (pre-commit : rapide ; pre-push : tout).
- Après un changement de l'API : `python manage.py spectacular --file docs/api/openapi.yaml`, puis répercuter dans `dams`.
- Styles de l'interface téléphone : `cd theme`, `npm install` une fois, puis `npm run build` après un changement de classes dans un gabarit (le CSS construit est versionné ; le serveur n'a pas besoin de Node).

## Quel document ouvrir

| Tu veux | Ouvre |
|---|---|
| Savoir comment on code ici | [rules/CONVENTIONS.md](rules/CONVENTIONS.md) |
| Faire un écran comme les autres (couleurs, écarts) | [rules/INTERFACE.md](rules/INTERFACE.md) |
| Savoir ce qui reste à faire | [docs/ROADMAP.md](docs/ROADMAP.md) |
| Comprendre comment c'est construit | [docs/architecture/ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md) |
| Vérifier la sécurité, les sauvegardes | [docs/architecture/SECURITY.md](docs/architecture/SECURITY.md) |
| Mettre en production (jour J) | [docs/DEPLOIEMENT.md](docs/DEPLOIEMENT.md) |
| Retrouver pourquoi on a décidé X | [docs/JOURNAL_DECISIONS.md](docs/JOURNAL_DECISIONS.md) |
| Voir les erreurs déjà rencontrées | [docs/JOURNAL_INCIDENTS.md](docs/JOURNAL_INCIDENTS.md) |
| Lire un audit | [docs/audits/](docs/audits/) |
| Le détail d'une app | `APP_<NOM>.md` à la racine de l'app : [cessions](cessions/APP_CESSIONS.md), [cultures](cultures/APP_CULTURES.md), [engagements](engagements/APP_ENGAGEMENTS.md), [finance](finance/APP_FINANCE.md), [interface](interface/APP_INTERFACE.md), [rapports](rapports/APP_RAPPORTS.md), [users](users/APP_USER.md) |

## Correspondance avec le skill
- Arborescence du skill, niveau léger, avec un dossier `docs/audits/` en plus (rapports figés et datés).
- Les `APP_<NOM>.md` existants sont gardés à leur place et tiennent le rôle des documents de module.
- Les contrats d'API avec `dams` sont tenus dans le dépôt `dams` (`docs/api/`) ; l'API de `dams_agro` (`/api/v1/`) est décrite par son schéma OpenAPI généré, `docs/api/openapi.yaml` (servi aussi par `/api/v1/schema/`, avec la clé).
