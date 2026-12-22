# Architecture

> Profil : Architecte applicatif. Régime : vivant (mis à jour dans le même commit que le changement qu'il décrit).

## Vue d'ensemble
Un même propriétaire détient deux sociétés : la production (le champ, cette application) et la distribution (DAMS Distribution, dépôt `dams`). Le champ sème, récolte et vend une partie sur place ; le reste part à la distribution, qui le vend. La distribution ne paie que le transport. Projet Django unique (`dams_champs`), rendu côté serveur, avec une API REST consommée par `dams`.

## Composants et flux

| App | Rôle | Document |
|---|---|---|
| `users` | Comptes (connexion par téléphone) et agents de terrain sans compte | [APP_USER.md](../../users/APP_USER.md) |
| `cultures` | Fiches de culture, passages de récolte, clôture, rapports de cycle | [APP_CULTURES.md](../../cultures/APP_CULTURES.md) |
| `finance` | Opérations (revenus, dépenses, stock), corrections, produits, production par agent, solde | [APP_FINANCE.md](../../finance/APP_FINANCE.md) |
| `rapports` | Rapports journaliers des superviseurs et évaluation des agents | [APP_RAPPORTS.md](../../rapports/APP_RAPPORTS.md) |
| `engagements` | Sommes payées par DAMS Distribution pour les besoins du champ | [APP_ENGAGEMENTS.md](../../engagements/APP_ENGAGEMENTS.md) |
| `cessions` | Produits envoyés à DAMS Distribution, avec leur prix de cession | [APP_CESSIONS.md](../../cessions/APP_CESSIONS.md) |

Flux avec `dams` :
- Cession : `dams_agro` appelle `POST /api/cessions/` de `dams`, qui crée un lot d'entrepôt. Contrat tenu dans `dams` : `docs/api/API_CESSIONS.md`.
- Engagements : `dams` appelle `/api/v1/engagements/` (clé API). Contrat tenu dans `dams` : `docs/api/dams_agro_engagements.md`.
- Lecture : `dams` (app `analyse_champ`) lit les autres endpoints `/api/v1/` pour les écrans de la Direction.
- API de `dams_agro` : versionnée (`/api/v1/`, `dams_champs/api_urls.py`), réservée à `dams` par clé, JSON seulement ;
  contrat décrit par le schéma OpenAPI généré, versionné dans `docs/api/openapi.yaml` et vérifié par
  `scripts/ci_locale.py`. Une nouvelle version seulement si le contrat casse ; un ajout reste en v1.

## Règles métier et rôles
- Responsable technique (`type_user='superviseur'`) : rapports, agents, cultures.
- Responsable financier (`type_user='finance'`) : opérations, produits, engagements, cessions.
- Règles du pont avec DAMS Distribution : voir [JOURNAL_DECISIONS.md](../JOURNAL_DECISIONS.md) (entrées du 2026-12-18).
- Règles propres à chaque app : dans son `APP_<NOM>.md`.

## Dépendances externes
- DAMS Distribution (`dams`) : URL et clés dans `.env` (`DAMS_DISTRIBUTION_CESSIONS_URL`, `DAMS_DISTRIBUTION_OUTBOUND_API_KEY`, `DAMS_DISTRIBUTION_API_KEY`).

## Décisions structurantes
Voir [JOURNAL_DECISIONS.md](../JOURNAL_DECISIONS.md). Une décision qui engage l'architecture est remontée en ADR.
