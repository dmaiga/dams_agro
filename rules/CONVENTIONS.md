# Conventions DAMS Agro

> Profil : DevOps et Architecte applicatif. Régime : vivant (mis à jour dans le même commit que le code concerné).

## Paramètres du projet
Configuration choisie au démarrage, pas l'état du projet.
- Langue du code : mixte (noms de domaine en français, structure Django en anglais). Les documents Markdown gardent leurs accents.
- Vocabulaire du propriétaire : le même que dans `dams` (`data`, `architecture`, `audits`) ; français avec accents dans les documents, sans diacritiques dans les noms de fichiers. Dans les écrans, « envoi » plutôt que « cession ».
- Stack : Django 5.2 LTS (`Django>=5.2,<5.3` : correctifs de sécurité reçus, jamais 5.3 sans essai ; autres paquets épinglés, environnement virtuel `venv/` par projet, outils dans `requirements-dev.txt`), Django REST Framework, PostgreSQL (variables `DB_*`, psycopg 3), en développement comme en production (22/12/2026) ; migration des anciennes données SQLite par `scripts/migrer_vers_postgresql.py`, `requests`, WhiteNoise, `python-dotenv` (`.env`, modèle `.env.example`). Interface téléphone : Tailwind 3 + DaisyUI 4 construits dans `theme/` (Node au poste de développement seulement, CSS versionné), PWA ; voir [interface/APP_INTERFACE.md](../interface/APP_INTERFACE.md).
- Lecteurs de la documentation : les agents de code entre les sessions et le propriétaire (à confirmer).
- Niveau : léger. Type de projet : application web interne, monolithe Django avec interface téléphone (PWA), quelques utilisateurs (proposé le 22/12/2026, à confirmer). Criticité : moyenne, l'argent du champ s'y tient mais une panne courte se rattrape par une saisie différée (proposé, à confirmer).
- Hébergement par environnement : production sur le **cPanel de LWS** (Apache et Passenger, sous-domaine d'un domaine partagé avec d'autres applications ; HTTPS, pas de HSTS), configuré dans cPanel, hors du dépôt. Développement : poste local, ports 8001 pour `dams_agro`, 8000 pour `dams` ; tests sur téléphone par Tailscale.
- Données personnelles : oui (comptes et agents : nom, téléphone). API exposée : oui, réservée à `dams` par clé (en-tête `X-Api-Key`) sur tous les endpoints (lecture ; écriture des engagements). Tâches asynchrones : aucune. Réplication : non.
- Palier de supervision : minimal, `/health` public (200 si la base répond) à surveiller de l'extérieur (sonde de disponibilité gratuite) ; journaux de l'hébergement (cPanel), pas de journaux JSON (décision du 22/12/2026).

## Interface
Règles générales : skill regles-ui. Couleurs nommées, choix et écarts : [INTERFACE.md](INTERFACE.md) ; gabarit et pièces communes : [interface/APP_INTERFACE.md](../interface/APP_INTERFACE.md).

## Objectif
Tenir la vérité du champ (cultures, récoltes, argent du champ) et transmettre à DAMS Distribution ce qu'elle doit connaître, sans écriture comptable entre les deux sociétés. Le détail métier va dans [ARCHITECTURE.md](../docs/architecture/ARCHITECTURE.md).

## Socle technique
- Configuration 12-factor : secrets et paramètres hors du code, démarrage refusé si une valeur obligatoire manque.
- Logs structurés en JSON, endpoint /health public minimal.
- Si Django : modèle User personnalisé défini avant la première migration.
- Si API exposée : versionnée (/api/v1/), schéma OpenAPI généré par le backend. Fait : `dams_champs/api_urls.py`, `docs/api/openapi.yaml` (drf-spectacular), JSON seulement, clé `X-Api-Key`. Une nouvelle version seulement si le contrat casse.
- UUID pour les identifiants exposés, dates en UTC au format ISO 8601. Écart accepté (22/12/2026) : l'API v1 garde des identifiants entiers, `dams` en a enregistré (correspondance des produits par `produit_id`) ; passer aux UUID demanderait une v2 et une reprise des deux côtés.
- Monolithe organisé par domaines métier tant que le besoin de séparer n'est pas démontré.

## Stockage et fichiers
- Zones distinctes : assets statiques, médias publics, fichiers privés.
- Jamais de pièce d'identité ni d'export sensible dans une zone publique.
- Contrôles à l'ingestion (type, taille, nom) avant tout enregistrement.

## Code
- La logique métier vit dans des services explicites, pas dans les vues, templates ni serializers.
- Les écritures liées sont atomiques. Les contraintes critiques sont garanties en base quand le moteur le permet.
- Une règle n'existe qu'à un endroit. Pas d'abstraction sans besoin actuel.
- Docstrings sans historique ni date : le pourquoi d'une décision va dans JOURNAL_DECISIONS.md.
- Les invariants propres à une app (corrections d'opérations, cessions sans écriture comptable) sont dans son `APP_<NOM>.md`.

## Git
- Un commit par changement logique, message court à l'impératif.
- Une branche par lot, fusionnée dans la branche de base puis supprimée.
- Jamais --no-verify. Aucun commit automatique : seul l'utilisateur ou la règle du projet le déclenche.

## Qualité minimale
- Tester les règles métier, permissions, transactions et contraintes de concurrence.
- Pas de requête par ligne (N+1) : `dams_champs/test_performance.py` mesure chaque page et adresse de l'API ; une nouvelle page s'y ajoute. Calculs en base (agrégats) plutôt qu'en boucle Python.
- Contrôles en local, sans GitHub Actions : `python scripts/ci_locale.py` (lint ruff sur tout le dépôt, migrations à jour, contrat de l'API à jour, tests en parallèle). Crochets `.githooks/pre-commit` (sans les tests) et `.githooks/pre-push` (tout) ; les activer une fois par poste : `git config core.hooksPath .githooks`.
- Aucun secret ni donnée personnelle réelle dans le dépôt.
- Règle métier ambiguë : la rendre visible et demander une décision plutôt que l'inventer.

## Règles promues
Règles issues du journal d'incidents (3 occurrences, ou première occurrence si sécurité ou perte de données). Chaque règle : énoncé sans date, lien vers l'entrée du journal.
- Dans un test, une apostrophe écrite en dur dans un gabarit n'est pas échappée : attendre `'`, pas `&#x27;`. Seule une valeur rendue par une variable est échappée. ([journal, test-echappement-html](../docs/JOURNAL_INCIDENTS.md))

## Hors de ce fichier
Règles métier et rôles : [ARCHITECTURE.md](../docs/architecture/ARCHITECTURE.md). Régimes et journaux : skill regles-docs. Historique et état : [ROADMAP.md](../docs/ROADMAP.md) et [JOURNAL_DECISIONS.md](../docs/JOURNAL_DECISIONS.md).
