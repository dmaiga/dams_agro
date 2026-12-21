# App : `finance`

## Rôle

Les opérations du champ : ventes (revenus), dépenses et achats de stock. Une opération a **un seul montant** ;
elle se corrige en la **modifiant** (historique de chaque modification) et s'annule avec un **motif**. Les totaux
sont de simples sommes des opérations non annulées. Décisions du 21/12/2026 :
[docs/JOURNAL_DECISIONS.md](../docs/JOURNAL_DECISIONS.md).

Réservé au responsable financier : toutes les vues passent par `finance_requise` (connexion obligatoire, un
superviseur reçoit `403` même en tapant l'URL).

## Modèles

### `Categorie`

| Champ | Type | Notes |
|---|---|---|
| `nom` | CharField(100) | unique |
| `usage_type` | CharField | `depense`, `revenu`, `stock`, `both` (« les deux ») |
| `description` | TextField | blank |

Les formulaires filtrent les catégories selon le type d'opération. Les ventes n'ont en pratique pas de catégorie.

### `Operation`

| Champ | Type | Notes |
|---|---|---|
| `operation_type` | CharField | `revenu`, `depense`, `stock` (un achat de stock compte en dépense) |
| `categorie` | FK `Categorie` | null ; obligatoire pour une dépense |
| `label` | CharField(255) | libellé |
| `quantity`, `unit_price` | DecimalField | null |
| `amount` | DecimalField | `quantity × unit_price`, sauf si `is_manual_amount` |
| `is_manual_amount` | BooleanField | montant saisi directement (dépense sans quantité, opération d'un engagement, ancienne correction au prix inconnu) |
| `operation_date` | DateField | |
| `note` | TextField | blank |
| `est_annulee`, `annulee_le`, `motif_annulation` | | annulation : l'opération reste visible et ne compte plus |
| `created_at` | DateTimeField | auto |

`est_generee` : opération créée par un engagement (`engagement_origine`, `remboursement_origine`) ; elle ne se
modifie ni ne s'annule ici, et n'apparaît pas dans la liste web.

### `HistoriqueOperation`

Une ligne par modification ou annulation : `operation`, `action` (`modification`, `annulation`), `utilisateur`,
`avant` et `apres` (JSON, seulement les champs changés, libellés en français, nombres à deux décimales),
`motif`, `date_action`.

### `Produit`, `ProductionAgent`

Produit suivi né d'une opération de stock, et répartition de sa production entre agents. **Jamais utilisés en
production au 21/12/2026** (aucune opération de stock) : à revoir à l'étape 4 de la feuille de route. Les quantités
sont des entiers ; `stock_restant` ignore les quantités offertes et `production_est_equilibree` lit un attribut
inexistant (défauts connus, voir l'audit du 18/12/2026).

### `ParametreFinancier` (singleton, `pk=1`)

`solde_ajuster` et `note` : solde d'avant le système et corrections d'alignement. **Interne au champ** : éditable
dans l'admin Django par le seul superadministrateur, jamais affiché au responsable financier, **jamais exposé à
`dams`** par l'API.

## Saisie et correction (`forms.py`, `services.py`)

- **Vente** (`RevenueForm`) : quantité × prix unitaire, tous deux obligatoires et positifs.
- **Dépense** (`ExpenseForm`) : catégorie et **montant** ; quantité et prix unitaire facultatifs (s'ils sont donnés
  ensemble, le montant vaut leur produit).
- **Achat de stock** (`StockForm`) : quantité × prix ; crée le `Produit` à la première saisie seulement.
- **Modifier** (`operation_update`, `/finance/<pk>/modifier/`) : même formulaire que la saisie, plus un motif
  facultatif. `modifier_operation` enregistre et trace l'avant et l'après des seuls champs changés ; rien n'est
  tracé si rien ne change. Le type ne change pas : une opération du mauvais type s'annule et se ressaisit.
- **Annuler** (`operation_annuler`, POST `/finance/<pk>/annuler/`) : motif obligatoire.
- **Totaux** (`services.totaux`) : revenus, dépenses (dont stock) et résultat, opérations annulées exclues. La liste
  web et `/api/dashboard/` utilisent la même fonction.

## Reprise des anciennes corrections (migrations 0011 à 0013)

Les anciennes opérations de correction (`corrects_operation`, montant seul) ont été reportées dans leur opération
d'origine puis supprimées : le montant corrigé devient le montant ; le prix unitaire est recalculé s'il tombe juste
au centime, sinon il est effacé et le montant gardé tel quel ; chaque report est inscrit à l'historique, à la date
de l'ancienne correction, avec sa note. La même migration passe en dépenses les deux transports saisis en revenus
(n° 96 et 114). Vérifié le 21/12/2026 sur une copie de la base de production : 181 → 178 opérations, revenus
1 027 100, dépenses 1 133 200. Test : `finance.tests.MigrationCorrectionsTests`.

## API REST (lecture, consommée par `dams`)

Sans authentification aujourd'hui (à protéger : feuille de route, socle).

### `GET /api/dashboard/` (filtres de période : `period`, `date_from`, `date_to`)

| Clé | Description |
|---|---|
| `revenus`, `depenses` | sommes des opérations non annulées de la période (nombres) |
| `solde`, `resultat` | revenus − dépenses ; **sans** l'ajustement interne |
| `nombre_operations` | opérations non annulées de la période |
| `nombre_produits`, `nombre_agents` | produits suivis, agents distincts avec production |

### `GET /api/operations/` (filtres de période, `type`, `categorie`) et `GET /api/operations/<pk>/`

Liste : `id`, `operation_type`, `categorie`, `categorie_nom`, `label`, `quantity`, `montant`, `est_modifiee`,
`est_annulee`, `operation_date`. Détail : en plus `unit_price`, `note`, `annulee_le`, `motif_annulation`,
`created_at`, `historique` (`action`, `action_display`, `date_action`, `avant`, `apres`, `motif`). Les opérations
annulées sont dans la liste, marquées.

### Autres

`GET /api/categories/`, `GET /api/produits/`, `GET /api/produits/<pk>/`, `GET /api/agents/` (performances des
agents).

## Tests

`finance/tests.py` : modification et historique, dépense au montant, annulation, totaux identiques web et API sans
ajustement, contrat lu par `dams`, accès refusé au superviseur, migration des anciennes corrections.
