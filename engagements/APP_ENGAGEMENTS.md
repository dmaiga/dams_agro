# App : `engagements`

## Rôle

Intégration avec **DAMS Distribution** (application externe des superviseurs).
Permet à un superviseur, qui n'a pas de compte dans dams_agro, de déclarer un
engagement financier au profit du champ et d'en suivre les remboursements.

**Gardé tel quel** (décision du 22/12/2026) : `dams` s'en sert encore (création, synchronisation, lecture). Pas
d'écran dans l'interface téléphone ; ses écrans gardent l'ancien gabarit, ouverts depuis « Plus » → Engagements.

C'est le **seul module du repo consommé en écriture** par une application
externe — les autres endpoints `/api/v1/...` sont en lecture seule pour `dams`. Toute l'API exige la même clé
(voir « Authentification API »). Architecture : [docs/architecture/ARCHITECTURE.md](../docs/architecture/ARCHITECTURE.md).

La création d'un engagement se fait **exclusivement via l'API** (DAMS
Distribution). Aucune création web : l'interface web (réservée au responsable
financier) ne sert qu'à consulter les engagements et enregistrer leurs
remboursements.

---

## Contexte métier

Un superviseur peut intervenir financièrement de deux manières :

| Nature              | Le champ reçoit du cash ? | Impact sur le solde |
|---------------------|---------------------------|----------------------|
| `avance_tresorerie` | Oui                       | Augmente (Operation revenu générée) |
| `depense_compte`    | Non (le superviseur paie directement le fournisseur) | Aucun (aucune Operation générée) |

Dans les deux cas, une dette envers le superviseur est créée
(`montant_initial`), remboursable en une ou plusieurs fois. Le remboursement
est toujours une sortie de cash réelle du champ → génère systématiquement une
`Operation` dépense, quelle que soit la nature de l'engagement d'origine.

---

## Modèles

### `EngagementFinancier`

| Champ                  | Type            | Notes                                                          |
|-------------------------|-----------------|-----------------------------------------------------------------|
| `nature`                | CharField       | `avance_tresorerie`, `depense_compte`                          |
| `reference_superviseur`| CharField       | Identifiant/nom du superviseur côté DAMS Distribution (pas de FK — aucun compte dans dams_agro) |
| `reference_externe`    | CharField       | Référence de l'engagement côté DAMS Distribution               |
| `technicien`            | FK `users.User` | Technicien dams_agro concerné, si connu (optionnel)             |
| `montant_initial`       | DecimalField    |                                                                  |
| `label`                 | CharField       | Motif de l'engagement                                           |
| `date_engagement`       | DateField       |                                                                  |
| `note`                  | TextField       | blank                                                            |
| `operation_generee`     | FK `finance.Operation` | Operation revenu auto-créée, uniquement si `avance_tresorerie` |
| `created_at`             | DateTimeField   | auto                                                             |

Propriétés calculées (jamais stockées) :
`montant_rembourse`, `reste_a_rembourser`, `etat` (`ouvert` / `partiel` / `solde`).

### `RemboursementEngagement`

| Champ               | Type                   | Notes                                   |
|----------------------|------------------------|-------------------------------------------|
| `engagement`         | FK `EngagementFinancier` | `related_name='remboursements'`         |
| `montant`            | DecimalField           |                                          |
| `date_remboursement` | DateField              |                                          |
| `reference_externe`  | CharField              | Référence côté DAMS Distribution         |
| `note`               | TextField              | blank                                    |
| `operation_generee`  | FK `finance.Operation` | Operation dépense auto-créée, systématique |
| `created_at`          | DateTimeField          | auto                                      |

---

## Articulation avec `finance` — invariant respecté

Aucune modification de `finance/models.py`. Le service `engagements/services.py`
ne fait que **créer** de nouvelles `Operation` (jamais en modifier une
existante), dans une transaction avec l'engagement ou le remboursement :

- Création d'un engagement `avance_tresorerie` → `Operation(type='revenu')`.
- Création d'un engagement `depense_compte` → aucune `Operation`.
- Tout remboursement (quelle que soit la nature) → `Operation(type='depense')`.

Les catégories `"Avance superviseur (engagement)"` et
`"Remboursement engagement"` sont créées automatiquement (`get_or_create`)
la première fois — DAMS Distribution n'a pas besoin de connaître les ids de
`Categorie` internes.

Validation : un remboursement doit être `> 0` et `<= reste_a_rembourser` de
l'engagement (`ValidationError` → 400 côté API). L'engagement est verrouillé pendant l'enregistrement : deux
remboursements simultanés ne dépassent pas le reste dû.

Les opérations générées sont exclues des ventes, des dépenses et de l'historique de l'interface téléphone
(`finance.services.operations_saisies`) ; elles comptent dans les totaux.

---

## Authentification API

`HasDamsDistributionAPIKey` (`dams_champs/api_cle.py`), règle par défaut de toute l'API depuis le 22/12/2026 :
en-tête `X-Api-Key` comparé (temps constant, `hmac.compare_digest`) à la
variable d'environnement `DAMS_DISTRIBUTION_API_KEY`. Rien en dur, secret
configurable via `.env` (modèle : `.env.example`).

---

## API REST

### `POST /api/v1/engagements/`

Crée un engagement. Payload : `nature`, `montant_initial`, `label`,
`reference_superviseur`, `reference_externe` (optionnel), `technicien`
(optionnel), `date_engagement` (optionnel, défaut aujourd'hui), `note`
(optionnel).

### `GET /api/v1/engagements/`

Liste (filtres `nature`, `technicien`, `reference_superviseur`, `etat`, +
`DateFilterMixin` sur `date_engagement`). `reference_superviseur` permet à un
superviseur DAMS Distribution de ne récupérer que ses propres engagements
sans tout paginer côté client.

### `GET /api/v1/engagements/dashboard/`

Indicateurs agrégés — même logique que `finance`'s `/api/v1/dashboard/`.
Filtrable par `reference_superviseur` (vue superviseur) ou global (vue
direction), + `DateFilterMixin` sur `date_engagement`.

Réponse :
```json
{
  "nombre_engagements": 2,
  "total_engage": "100000.00",
  "total_avance_tresorerie": "50000.00",
  "total_depense_compte": "50000.00",
  "total_rembourse": "72000.00",
  "reste_a_rembourser": "28000.00",
  "nombre_ouverts": 0,
  "nombre_partiels": 1,
  "nombre_soldes": 1
}
```

### `GET /api/v1/engagements/<pk>/`

Détail complet avec `remboursements` imbriqués.

### `POST /api/v1/engagements/<pk>/remboursements/`

Enregistre un remboursement partiel ou total. Payload : `montant`,
`date_remboursement` (optionnel), `reference_externe` (optionnel), `note`
(optionnel). Retourne 400 si le montant dépasse le reste à rembourser.

### `GET /api/v1/engagements/<pk>/remboursements/`

Liste les remboursements d'un engagement.

---

## Interface web (responsable financier uniquement)

Accessible depuis le menu « Plus » → Argent → **Engagements** de l'interface téléphone (responsable financier) ;
les écrans eux-mêmes gardent l'ancien gabarit `users/templates/base.html`.
Ce module est **exclusivement réservé au responsable financier** : un
technicien (`user.est_superviseur`) reçoit un `403 PermissionDenied` sur
n'importe laquelle de ces vues, même en accédant directement à l'URL — il n'a
aucun accès à la gestion des dettes/engagements. N'affecte en rien les
écrans de la finance.

| URL                              | Vue                     | Rôle                              |
|------------------------------------|-------------------------|--------------------------------------|
| `/engagements/`                    | `engagement_list`        | Liste (lecture seule)                |
| `/engagements/<pk>/`               | `engagement_detail`      | Détail + historique remboursements   |
| `/engagements/<pk>/rembourser/`    | `remboursement_create`   | Formulaire de remboursement           |

Aucune vue de création côté web : `engagements/forms.py` ne contient que
`RemboursementForm`, qui appelle `engagements/services.py.enregistrer_remboursement`
— la même fonction que l'API, aucune logique dupliquée.

---

## Règles métier

1. `depense_compte` ne génère jamais d'`Operation` — le solde ne doit pas augmenter.
2. `avance_tresorerie` génère toujours une `Operation` revenu à la création.
3. Tout remboursement génère toujours une `Operation` dépense.
4. Un remboursement ne peut jamais dépasser le reste à rembourser.
5. `montant_rembourse`, `reste_a_rembourser`, `etat` sont calculés, jamais stockés.
6. Seul module du repo acceptant POST/PATCH — authentifié par clé API dédiée.

---

## Tests

`engagements/tests.py` : clé exigée, avance (revenu généré, hors des ventes), dépense pour compte (aucune
opération), remboursements partiel puis total (dépenses générées, hors des dépenses saisies), dépassement refusé,
liste filtrée et tableau de bord.
