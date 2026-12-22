# App : `rapports`

## Rôle

Collecte de données opérationnelles de la ferme DAMS.
Permet aux superviseurs de consigner quotidiennement les activités,
documenter les incidents terrain, et évaluer nominativement les agents.

---

## Modèles

### `RapportJournalier`

| Champ              | Type          | Notes                        |
|--------------------|---------------|------------------------------|
| `superviseur`      | FK User       | `related_name="rapports"`    |
| `date`             | DateField     | Date effective des travaux   |
| `activite_realisee`| TextField     | Résumé des travaux           |
| `probleme`         | TextField     | Problème rencontré (blank)   |
| `solution`         | TextField     | Solution appliquée (blank)   |
| `resultat_obtenu`  | TextField     | Résultat concret (blank)     |
| `created_at`       | DateTimeField | auto                         |

---

### `ParticipationAgent`

Ligne d'évaluation nominative : un agent par rapport.

**Contrainte :** `unique_together = (rapport, agent)`

| Champ         | Type                   | Notes                            |
|---------------|------------------------|----------------------------------|
| `rapport`     | FK RapportJournalier   | `related_name="participants"`    |
| `agent`       | FK Agent               | `related_name="participations"`  |
| `implication` | PositiveSmallIntegerField | Choices 1–5 (voir ci-dessous)  |
| `maitrise`    | PositiveSmallIntegerField | Choices 1–5 (voir ci-dessous)  |
| `observation` | CharField(255)         | Note libre (blank)               |

#### `NiveauImplication` (IntegerChoices)

| Valeur | Label          |
|--------|----------------|
| 1      | 1 - Faible     |
| 2      | 2 - Moyenne    |
| 3      | 3 - Bonne      |
| 4      | 4 - Très bonne |
| 5      | 5 - Excellente |

#### `NiveauMaitrise` (IntegerChoices)

| Valeur | Label              |
|--------|--------------------|
| 1      | 1 - Débutant       |
| 2      | 2 - En apprentissage |
| 3      | 3 - Autonome       |
| 4      | 4 - Bonne maîtrise |
| 5      | 5 - Expert         |

Le préfixe numérique est intentionnel pour la lisibilité directe dans les selects et l'API.
Côté `dams` : afficher `implication_display` tel quel → `"Moussa : 1 - Faible"`.

---

## Isolation des données

- Accès : responsable technique seulement (`users.acces.technique_requise`) ; tout autre compte reçoit 403.
- Liste : `rapports_du_superviseur(request.user, ...)` (`services.py`)
- Détail : `get_object_or_404(RapportJournalier, pk=pk, superviseur=request.user)` (anti-IDOR)
- Agents proposés : `agents_proposes(request.user)`, soit `superviseur=request.user, actif=True` ; un identifiant
  d'agent envoyé hors de cette liste est refusé par le formulaire.

---

## Écrans (interface téléphone, lot 3.1)

D'après `docs/design/maquette/` (« Agro, responsable technique »), gabarit `base_operations.html`.

- **Liste** `rapport_list` (`/rapports/`) : du plus récent au plus ancien, recherche (`?q=`, sur activité, problème,
  solution, résultat), filtre par mois (`?mois=2026-12`), 20 par page. Chaque rapport montre son nombre d'agents ;
  pastille « Enregistré », ou « Agent à noter » quand aucun agent n'est noté.
- **Rapport du jour** `rapport_create` (`/rapports/nouveau/`) : 3 étapes sur une seule page (les travaux : date,
  activité, et un interrupteur « Un problème rencontré ? » qui montre problème et solution ; les agents présents ; la
  relecture), un seul envoi (décision du 22/12/2026). Le résultat obtenu n'est plus demandé (champ gardé en base et
  dans l'API, vide pour les nouveaux rapports). `static/rapports/rapport-du-jour.js`
  montre une étape à la fois et contrôle l'étape avant « Suivant » ; sans JavaScript, toutes les étapes sont visibles
  et le serveur contrôle tout. Après une erreur du serveur, la page s'ouvre sur la première étape en erreur.
  - Formulaires (`forms.py`) : `RapportJournalierForm` (date des travaux, pas dans le futur ; activité obligatoire ;
    problème et solution facultatifs)
    et `presences_formset` : une ligne `PresenceForm` par agent actif (présent, implication et maîtrise de 1 à 5,
    observation). Un agent figure une fois au plus.
  - Enregistrement : `services.creer_rapport`, rapport et présences dans une même transaction.
  - Plusieurs rapports le même jour restent possibles (cas présents dans les données).
- **Détail** `rapport_detail` (`/rapports/<pk>/`) : champs du rapport, agents présents avec
  « Implication 4 (Très bonne), maîtrise 3 (Autonome) » (`implication_libelle`, `maitrise_libelle` du modèle) et
  l'observation.

Un rapport ne se modifie pas encore depuis l'interface.

---

## API REST

### `GET /api/v1/rapports/`

Pagination : 20/page (`RapportPagination`).
`select_related("superviseur")` + `prefetch_related("participants", "participants__agent")`.

**Filtres :** `?period=today|week|month|year`, `?date_from=`, `?date_to=`, `?superviseur=<id>`

### `GET /api/v1/rapports/<pk>/`

Détail complet avec `nombre_participants` (champ calculé dans le serializer).

### `GET /api/v1/superviseurs/`

Retourne les users ayant au moins un rapport (`rapports__isnull=False`, distinct).
Utilisé pour alimenter les filtres côté `dams`.

---

## Serializers

### `ParticipationAgentSerializer`

| Champ               | Description                              |
|---------------------|------------------------------------------|
| `implication`       | Valeur entière (1–5)                     |
| `implication_display` | Label complet ex : `"1 - Faible"`     |
| `maitrise`          | Valeur entière (1–5)                     |
| `maitrise_display`  | Label complet ex : `"3 - Autonome"`     |

---

## Règles métier

1. Un superviseur ne voit que ses propres rapports (isolation stricte) ; les pages sont réservées au responsable
   technique.
2. L'évaluation (implication, maîtrise) est nominative et par rapport.
3. Un couple `(rapport, agent)` est unique — pas de doublon par journée.
4. Les labels incluent le chiffre en préfixe pour comparaison directe.
5. La date des travaux n'est pas dans le futur.
6. Seuls les agents actifs du superviseur se notent ; le rapport et ses agents s'enregistrent ensemble ou pas du tout.

## Tests

`rapports/tests.py` : accès par rôle, isolation, rapport du jour (agents proposés, enregistrement avec et sans
agent, activité obligatoire, date future, agent étranger, inactif ou en double, note hors échelle), liste (statut,
recherche, mois, pagination qui garde les filtres), détail.
