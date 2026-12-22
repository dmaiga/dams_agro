# App : `finance`

## Rôle

Les opérations du champ : ventes (revenus) et dépenses. Pas de stock du champ (décision du 21/12/2026, retiré à l'étape 4). Une opération a **un seul montant** ;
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
| `usage_type` | CharField | `depense` (défaut) ou `revenu` ; « stock » et « les deux » sont devenus `depense` (migration 0016) |
| `description` | TextField | blank |

Les formulaires filtrent les catégories selon le type d'opération. Les ventes n'ont en pratique pas de catégorie.

### `Operation`

| Champ | Type | Notes |
|---|---|---|
| `operation_type` | CharField | `revenu` ou `depense` |
| `categorie` | FK `Categorie` | null ; obligatoire pour une dépense |
| `label` | CharField(255) | libellé ; pour une vente : « Vente : <produit> », donné à la saisie et quand le produit change |
| `produit_vendu` | FK `cessions.ProduitAgricole` | null, `PROTECT` ; vente seulement : liste unique des produits du champ, la même que pour les envois |
| `quantity`, `unit_price` | DecimalField | null |
| `amount` | DecimalField | `quantity × unit_price`, sauf si `is_manual_amount` |
| `is_manual_amount` | BooleanField | montant saisi directement (dépense sans quantité, opération d'un engagement, ancienne correction au prix inconnu) |
| `operation_date` | DateField | |
| `note` | TextField | blank |
| `est_annulee`, `annulee_le`, `motif_annulation` | | annulation : l'opération reste visible et ne compte plus |
| `created_at` | DateTimeField | auto |

`est_generee` : opération créée par un engagement (`engagement_origine`, `remboursement_origine`) ; elle ne se
modifie ni ne s'annule ici, et n'apparaît ni dans les ventes, ni dans les dépenses, ni dans l'historique.

### `HistoriqueOperation`

Une ligne par modification ou annulation (le produit y est écrit par son `nom_affiche`) : `operation`, `action` (`modification`, `annulation`), `utilisateur`,
`avant` et `apres` (JSON, seulement les champs changés, libellés en français, nombres à deux décimales),
`motif`, `date_action`. `changements` : (champ, avant, après) lisibles pour l'écran (« 10 500 », type « dépense »),
sans les valeurs inchangées que gardaient les lignes de la reprise de l'étape 2.

### Stock et répartition : retirés

`Produit` (produit suivi né d'une opération de stock), `ProductionAgent` (répartition de sa production entre agents)
et les opérations de stock ont été supprimés le 22/12/2026 (migration 0016) : jamais utilisés en production (aucune
ligne), pas de stock du champ (décision du 21/12/2026). La migration refuse de s'appliquer s'il reste une opération
de stock. `dams` ne lit plus `/api/produits/` ni `/api/agents/` (pages retirées de `analyse_champ` le même jour).

### `ParametreFinancier` (singleton, `pk=1`)

`solde_ajuster` et `note` : solde d'avant le système et corrections d'alignement. **Interne au champ** : éditable
dans l'admin Django par le seul superadministrateur, jamais affiché au responsable financier, **jamais exposé à
`dams`** par l'API.

## Saisie et correction (`forms.py`, `services.py`)

- **Vente** (`VenteForm`) : produit, quantité, prix unitaire, date, commentaire (voir « Ventes » ci-dessous).
- **Dépense** (`ExpenseForm`) : catégorie et **montant** ; quantité et prix unitaire facultatifs (s'ils sont donnés
  ensemble, le montant vaut leur produit).
- **Modifier** (`vente_update`, `depense_update`) : même formulaire que la saisie, plus un motif **obligatoire**
  (« Pourquoi cette correction ? », décision du 22/12/2026). `modifier_operation` enregistre et trace l'avant et l'après des seuls champs changés ; rien n'est
  tracé si rien ne change. Le type ne change pas : une opération du mauvais type s'annule et se ressaisit.
- **Annuler** (`vente_annuler`, `depense_annuler`, POST) : motif obligatoire.
- **Totaux** (`services.totaux`) : revenus, dépenses et résultat, opérations annulées exclues. L'accueil du
  responsable financier et `/api/v1/dashboard/` utilisent la même fonction.

## Ventes (interface téléphone, lot 3.2 ; `views_ventes.py`)

Décisions du 21/12/2026 : une vente sur un seul écran, produit choisi dans une liste remplie à partir des ventes,
nouveau produit possible, pas d'unité affichée, pas de contrôle de stock.

- **Liste** `vente_list` (`/finance/ventes/`) : `services.ventes()`, soit les revenus saisis au champ (les avances
  créées par un engagement n'en sont pas), annulées comprises et barrées ; recherche (`?q=`, produit, libellé,
  commentaire), filtre par mois (`?mois=2026-12`), 20 par page, total des ventes non annulées du filtre. Pastilles :
  Enregistrée, Corrigée (au moins une modification, hors reprise du produit), Prix à vérifier (prix unitaire
  inconnu), Produit à préciser, Annulée.
- **Nouvelle vente** `vente_create` : `VenteForm` (`cessions.forms.ChoixProduitMixin`). Produit de la liste
  (`cessions.ProduitAgricole`), dans une liste déroulante avec recherche ; ou interrupteur « Nouveau produit », qui
  masque la liste et montre le nom à taper (`cessions.services.produit_par_nom` : un nom déjà connu, majuscules
  ignorées, reprend le produit existant ; sinon il est créé, unité `unité`). L'interrupteur décide, jamais les deux.
  Commentaire derrière un interrupteur « Ajouter un commentaire » (décision du 22/12/2026). Quantité et prix obligatoires et positifs ; montant
  = quantité × prix, affiché pendant la saisie (`static/finance/vente.js`).
- **Détail** `vente_detail` : valeurs, historique lisible, correction, annulation avec motif (`vente_annuler`).
- **Correction** `vente_update` : même formulaire plus un motif obligatoire ; `modifier_operation` trace l'avant et l'après,
  produit compris. Une vente reprise au montant seul (prix unitaire inconnu, n° 73) garde son montant tant
  qu'aucun prix n'est donné.
- Les anciennes adresses d'une vente (`revenue_create`, `operation_detail`, `operation_update`) mènent à ces écrans.

## Dépenses (interface téléphone, lot 3.3 ; `views_depenses.py`)

Décision du 21/12/2026 : la dépense se saisit sur un écran (catégorie, libellé, montant, date, note), avec les
catégories de la production.

- **Liste** `depense_list` (`/finance/depenses/`) : `services.depenses()` (dépenses saisies au
  champ, annulées comprises et barrées) ; recherche (`?q=`, libellé, catégorie, note), filtres par mois
  (`?mois=`) et par catégorie (`?categorie=`), 20 par page, total du filtre. Pastilles : Enregistrée, Corrigée,
  Annulée.
- **Nouvelle dépense** `depense_create` : `ExpenseForm`. Catégorie dans une liste déroulante avec recherche, parmi
  celles de la production (`forms.USAGES_DEPENSE` : `depense`) ; note derrière un interrupteur. Quantité et prix unitaire repliés, facultatifs : donnés
  ensemble, ils calculent le montant, alors non modifiable (`static/finance/depense.js`).
- **Détail** `depense_detail`, **correction** `depense_update` (motif, historique), **annulation**
  `depense_annuler`. Morceaux communs avec la vente : `_historique.html`, `_annuler.html`.
- Les anciennes adresses d'une dépense (`expense_create`, `operation_detail`, `operation_update`) mènent à ces
  écrans.

## Catégories (`category_list`, `/finance/categories/`, menu « Plus »)

Catégories proposées pour une dépense, avec leur nombre d'opérations, et ajout d'une nouvelle (`CategorieForm` :
nom nettoyé avec une majuscule, refusé s'il existe déjà sans tenir compte des majuscules, usage `depense`). Les
catégories de revenus sont listées à part (aucune vente n'en a).

## Reprise des ventes en texte libre (migrations 0014 et 0015)

0014 ajoute `produit_vendu`. 0015 relie chaque vente à son produit, reconnu dans le libellé (sans accents ni
majuscules ; « conbre » compris) ; un produit déjà dans la liste est repris (« concombre », créé par un envoi), les
autres sont créés (noms et unités ensuite normalisés par `cessions` 0004 : minuscules, `unité`). Le libellé ne
change pas ; la reprise est inscrite à l'historique (motif
`services.MOTIF_REPRISE`). Une vente non reconnue resterait « Produit à préciser ». Vérifié le 22/12/2026 sur une
copie de la base de production, après les migrations de l'étape 2 : 65 ventes, 65 reliées, 7 produits (aubergine,
concombre, glace, gombo, maïs, piment, tomate), total des ventes inchangé (1 027 100). Test :
`finance.tests.MigrationRepriseVentesTests`.

## Reprise des anciennes corrections (migrations 0011 à 0013)

Les anciennes opérations de correction (`corrects_operation`, montant seul) ont été reportées dans leur opération
d'origine puis supprimées : le montant corrigé devient le montant ; le prix unitaire est recalculé s'il tombe juste
au centime, sinon il est effacé et le montant gardé tel quel ; chaque report est inscrit à l'historique, à la date
de l'ancienne correction, avec sa note. La même migration passe en dépenses les deux transports saisis en revenus
(n° 96 et 114). Vérifié le 21/12/2026 sur une copie de la base de production : 181 → 178 opérations, revenus
1 027 100, dépenses 1 133 200. Test : `finance.tests.MigrationCorrectionsTests`.

## API REST (lecture, consommée par `dams`)

Réservée à `dams` : en-tête `X-Api-Key` exigé sur toute l'API (`dams_champs/api_cle.py`, clé
`DAMS_DISTRIBUTION_API_KEY`), sans session ; sinon 403. Tests : `dams_champs/tests.py`.

### `GET /api/v1/dashboard/` (filtres de période : `period`, `date_from`, `date_to`)

| Clé | Description |
|---|---|
| `revenus`, `depenses` | sommes des opérations non annulées de la période (nombres) |
| `solde`, `resultat` | revenus − dépenses ; **sans** l'ajustement interne |
| `nombre_operations` | opérations non annulées de la période |

### `GET /api/v1/operations/` (filtres de période, `type`, `categorie`) et `GET /api/v1/operations/<pk>/`

Liste : `id`, `operation_type`, `categorie`, `categorie_nom`, `label`, `quantity`, `montant`, `est_modifiee`,
`montant_initial` (montant avant la première modification du montant, s'il a changé, sinon `null` : `dams` montre
l'ancien et le nouveau sans lire le détail ; tiré de l'historique déjà chargé), `est_annulee`, `operation_date`. Détail : en plus `unit_price`, `note`, `annulee_le`, `motif_annulation`,
`created_at`, `historique` (`action`, `action_display`, `date_action`, `avant`, `apres`, `motif`). Les opérations
annulées sont dans la liste, marquées.

### Autres

`GET /api/v1/categories/`. `/api/produits/` et `/api/agents/` n'existent plus (22/12/2026).

## Tests

`finance/tests.py` : modification et historique, dépense au montant, annulation, totaux identiques web et API sans
ajustement, contrat lu par `dams`, accès refusé au superviseur, migration des anciennes corrections ; ventes
(produit de la liste ou nouveau, doublon de nom, champs obligatoires, correction du produit, prix inconnu, anciennes
adresses), liste (avances exclues, statuts, total, recherche, mois), historique lisible, migration de reprise ;
dépenses (catégories proposées, filtres et total, correction et annulation, une vente n'en est pas une, anciennes
adresses), catégories (ajout, nom déjà pris).
