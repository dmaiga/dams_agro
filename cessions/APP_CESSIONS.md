# App : `cessions`

## Rôle

Déclarer les produits du champ envoyés à **DAMS Distribution** (`dams`, dépôt voisin `../dams`). La cession est
**informative** : elle ne crée aucune `Operation`, n'est pas un revenu, ne modifie pas le solde du champ, et ne crée
aucune dette chez DAMS Distribution (qui ne paie que le transport). Le prix de cession sert à connaître la valeur et
la marge de la distribution. Décisions : [docs/JOURNAL_DECISIONS.md](../docs/JOURNAL_DECISIONS.md).

Chaque envoi est enregistré ici puis transmis à `dams` par HTTP. **L'enregistrement local est toujours acquis**,
quel que soit le sort de la transmission.

Dans les gabarits, on parle d'« envoi » : le mot « cession » reste dans le code.

## Modèles

### `ProduitAgricole`

Liste unique des produits du champ : ceux qu'on envoie et ceux qu'on vend (`finance.Operation.produit_vendu`,
lot 3.2). Sans lien avec `cultures`.

| Champ | Type | Notes |
|---|---|---|
| `nom` | CharField(150) | unique ; **en minuscules**, espaces nettoyés (`save`, `normaliser_nom`) ; à l'écran `nom_affiche` (« Gombo ») |
| `unite` | CharField(20) | `unité` (défaut), `kg`, `sac`, `caisse`, `botte` |
| `note` | TextField | blank |
| `created_at` | DateTimeField | auto |

Un produit se crée dans l'admin, depuis le formulaire d'envoi (« Pas dans la liste ? Nouveau produit », avec son
unité) ou depuis la vente (unité `unité`, la vente n'affiche pas d'unité). « Gombo », « GOMBO » et « gombo » sont le
même produit : `services.produit_par_nom` reprend le produit existant (décision du 22/12/2026). La migration 0004 a
mis les noms existants en minuscules (fusion des doublons de majuscules, envois et ventes rattachés au plus
ancien) et les produits en `kg` en `unité`. `dams` reçoit le nom en minuscules ; il relie déjà les produits par
`produit_id` et compare les noms sans majuscules.

### `Cession`

| Champ | Type | Notes |
|---|---|---|
| `produit` | FK `ProduitAgricole` | `PROTECT` |
| `quantite` | DecimalField | `> 0`, dans l'unité du produit |
| `prix_cession` | DecimalField | **prix unitaire**, `> 0` (même règle que `dams`) |
| `date_cession` | DateField | |
| `note` | TextField | blank |
| `idempotency_key` | UUIDField | unique, non éditable : renvoyer la même cession ne crée jamais deux lots chez `dams` |
| `statut` | CharField | `locale` (défaut), `transmise`, `echec`, `annulee` |
| `transmise_le` | DateTimeField | null |
| `annulee_le` | DateTimeField | null |
| `derniere_erreur` | TextField | message lisible de la dernière erreur de transmission |
| `created_at` | DateTimeField | auto |

## Règles métier

1. Une cession ne crée jamais d'`Operation` et n'impacte jamais le solde.
2. Une cession ne se modifie pas : une cession fausse **s'annule puis se refait** (« Refaire cet envoi » reprend
   ses valeurs dans un nouveau formulaire, avec une nouvelle clé).
3. Un envoi `locale` ou `echec` se **renvoie** (bouton « Renvoyer ») sans risque de doublon.
4. Annulation, décidée par DAMS Distribution selon l'état du lot :
   - lot intact : le lot est retiré chez `dams`, l'envoi passe `annulee` ;
   - cession jamais reçue par `dams` : l'envoi passe `annulee` ;
   - lot déjà remis, perdu ou payé : refus, l'envoi reste tel quel et le message de `dams` est affiché ; la
     distribution corrige alors la quantité reçue.
   Sans adresse de `dams` configurée, seul un envoi non transmis peut s'annuler.
5. Le produit est relié une fois pour toutes à un produit de `dams` (correspondance « Produits du champ » tenue
   par `dams`, clé : `ProduitAgricole.pk`) : au premier envoi, `dams` reprend un produit du même nom ou le crée
   « à classer ». Le champ choisit donc dans sa propre liste, sans lire celle de `dams`.

## Échanges avec DAMS Distribution (`services.py`)

Contrat de référence côté `dams` : `../dams/docs/api/API_CESSIONS.md`.

- `construire_payload(cession)` : `idempotency_key`, `produit` (nom), `produit_id`, `unite`, `quantite`,
  `prix_cession`, `date_cession`.
- `transmettre_cession(cession)` : `POST DAMS_DISTRIBUTION_CESSIONS_URL`, en-tête `X-Api-Key`. Succès :
  `transmise`. Échec : `echec` et `derniere_erreur` en clair (`message_erreur` : délai dépassé, serveur
  injoignable, clé refusée, ou le `detail` renvoyé par `dams`).
- `annuler_cession(cession)` : `POST <DAMS_DISTRIBUTION_CESSIONS_URL>/<idempotency_key>/annuler/`. Retourne
  `(annulée, message)`.

| Variable (`.env`) | Rôle |
|---|---|
| `DAMS_DISTRIBUTION_CESSIONS_URL` | URL de `POST /api/cessions/` de `dams` (vide : rien n'est transmis) |
| `DAMS_DISTRIBUTION_OUTBOUND_API_KEY` | Clé envoyée en `X-Api-Key` ; même valeur que `DAMS_CHAMPS_API_KEY` côté `dams` |

## Autorisation

Réservé au responsable financier : toutes les vues passent par `finance.views.finance_requise` (un superviseur
reçoit `403`, même en tapant l'URL).

## Interface téléphone (lot 3.3)

Gabarit `base_operations.html`, d'après les maquettes « Agro, responsable financier » (sans le stock ; retouches du 22/12/2026).

| URL | Vue | Rôle |
|---|---|---|
| `/cessions/` | `cession_list` | Liste : recherche (`?q=`, produit, erreur), onglets Tous, En échec (et en attente), Partis, Annulés (`?etat=`), 20 par page ; « Renvoyer » sur la carte d'un envoi non parti |
| `/cessions/creer/` | `cession_create` | Envoi sur un écran : produit dans une liste déroulante avec recherche, ou interrupteur « Nouveau produit » (nom et unité, la liste est masquée), quantité, prix de cession (pour information), date. `?depuis=<pk>` reprend un envoi annulé, date comprise. Mène au détail |
| `/cessions/<pk>/` | `cession_detail` | Valeurs, état, raison de l'échec ; Renvoyer, « Annuler puis renvoyer », Annuler ; « Refaire cet envoi » une fois annulé |
| `/cessions/<pk>/renvoyer/` | `cession_renvoyer` | POST, envoi `locale` ou `echec` ; mène au détail |
| `/cessions/<pk>/annuler/` | `cession_annuler` | POST ; avec `refaire`, rouvre l'envoi (`cession_create?depuis=`) une fois annulé |

Quantités affichées avec leur unité, au pluriel à partir de 2 sauf « kg » (`ProduitAgricole.quantite_avec_unite`,
balise `{% quantite_unite produit quantite %}`) : « 10 unités », « 16 kg ». Le choix « produit de la liste ou
nouveau produit » est partagé avec la vente : `forms.ChoixProduitMixin` et `interface/_choix_produit.html`.

Prix de cession : aide courte (« Environ 2 000 F de moins que votre prix de vente habituel. Pour information : ni
vente, ni dette. ») ; au choix d'un produit, `static/cessions/envoi.js` affiche son dernier prix de vente et le prix
conseillé (2 000 F de moins), d'après `finance.services.prix_de_vente_habituels` (dernière vente non annulée). Le
prix n'est pas rempli à la place de l'utilisateur.

## API REST (lecture, consommée par `dams`)

Sans authentification aujourd'hui (à protéger : voir [docs/ROADMAP.md](../docs/ROADMAP.md), socle).

- `GET /api/v1/cessions/` (filtre de dates sur `date_cession`, filtre `produit`) et `GET /api/v1/cessions/<pk>/` :
  champs `id`, `idempotency_key`, `produit`, `produit_nom`, `quantite`, `prix_cession`, `date_cession`, `statut`,
  `statut_display`, `transmise_le`, `annulee_le`, `note`, `created_at`.
- `GET /api/v1/cessions/dashboard/` : `nombre_cessions`, `quantite_totale`, `montant_total` (somme de
  `quantite × prix_cession`) sur les cessions de la période, **annulées exclues**, quel que soit le statut de
  transmission. `dams` l'affiche à part, « pour information » : ce n'est pas un chiffre d'affaires.

## Tests

`cessions/tests.py` : modèle, transmission, erreurs lisibles, annulation, vues (nouveau produit, renvoi,
annulation, « refaire » date comprise, « annuler puis renvoyer », détail, onglets et recherche, liste vide, accès
refusé au superviseur), API, noms et unités (minuscules, pluriel), migration 0004.

## Seed de démo

`python manage.py seed_cessions` crée le produit « concombre », aligné sur le produit « concombre » de `dams`.
