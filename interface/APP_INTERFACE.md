# App : `interface`

## Rôle

Interface téléphone de DAMS Agro (étape 3 de la [feuille de route](../docs/ROADMAP.md)) : une PWA au thème Antarès,
avec Tailwind et DaisyUI, reprise de l'interface des opérations de `dams` (`../dams/core/templates/base_operations.html`)
pour que les deux applications se ressemblent. Écrans de référence : `docs/design/maquette/`, sans la partie cultures ni
le stock (décisions du 21/12/2026).

Les pages migrent lot par lot (3.1 responsable technique, 3.2 ventes, 3.3 reste du financier). Tant qu'une page n'est
pas migrée, elle garde l'ancien gabarit Bootstrap (`users/templates/base.html`).

## Socle (lot 3.0)

- **Gabarit** `templates/base_operations.html` : menu latéral sur ordinateur, barre du bas sur téléphone (entrées du
  rôle puis « Plus »), menu « Plus » en feuille qui monte du bas, messages en toasts, bandeau « nouvelle version ».
  Blocs : `title`, `retour` (lien « Retour », `interface/_retour.html`), `eyebrow` (rôle par défaut), `page_title`,
  `actions`, `content`, `scripts`. Une page qui l'étend
  n'emploie aucune classe Bootstrap et n'affiche pas les messages elle-même.
- **Menu** `services/menu.py` : une seule source, par `type_user`.
  - Responsable financier (`finance`) : Accueil, Ventes, Dépenses, Envois (pastille : envois en échec) ; « Plus » :
    Argent (Catégories, Engagements : ancien écran, remboursements à saisir côté champ), Suivi (Historique). « Argent payé par la distribution » et la répartition entre agents
    des maquettes sont hors périmètre (décisions du 21/12/2026).
  - Responsable technique (`superviseur`) : Accueil, Rapports, Agents.
  - Autre compte : pas de menu.
  Une entrée peut porter un `compteur` (pastille, repris sur « Plus »).
- **Accueil** `views.accueil` (`/accueil/`, page d'arrivée après la connexion) :
  - financier : solde du champ (revenus − dépenses + ajustement interne, sans le détailler ; décision du 21/12/2026),
    argent entré et sorti, « À faire » (envois en échec), actions rapides Vente, Dépense, Envoi ;
  - technique : « À faire » (rapport du jour à écrire, ou fait), actions rapides ;
  - autre compte (sans rôle) : page « Votre compte n'a pas encore de rôle », avec la déconnexion.
- **Santé** `views_pwa.sante` (`/health`) : public, sans donnée, 200 si la base répond, 503 sinon (supervision).
- **PWA** `views_pwa.py` : manifeste (`/manifest.webmanifest`), service worker à la racine (`/sw.js`), page
  « hors ligne » (`/hors-ligne/`). Publiques, sans donnée. Seule la coque (`COQUE` : CSS, police, icônes, scripts) est
  en cache ; **jamais une page avec des données** (téléphones partagés). La version du cache est l'empreinte de la
  coque : un déploiement qui la change affiche « nouvelle version ». La déconnexion vide le cache (`pwa.js`).
- **Compte** `interface/_compte.html` (menu latéral et « Plus », tous les rôles) : nom, « Changer le mot de passe »
  (`MotDePasseView`, `/mot-de-passe/`, mène à l'accueil), « Se déconnecter ».
- **Balises** `templatetags/interface.py` : `{% menu_operations as menu %}`, `{% static_v 'chemin' %}` (adresse
  suivie d'une empreinte du contenu), `{% quantite_unite produit quantite %}` (« 10 unités »).
- **Scripts** (`static/interface/`, repris de `dams`) : `pwa.js`, `envoi-en-cours.js` (« En cours… » sur tout
  formulaire POST, pas de double envoi), `voir-plus.js` (`data-voir-plus="10"` et `.js-item`),
  `voir-mot-de-passe.js` (œil sur chaque champ mot de passe, toutes les pages), `searchable-select.js` (liste
  déroulante avec recherche : `<select class="js-searchable" data-search-placeholder="…">`). Propre à DAMS Agro :
  `interrupteur.js` (`interface/_interrupteur.html` : un interrupteur montre `data-montrer`, cache `data-cacher`, et
  avec `data-vider` vide les champs qu'il montrait quand on le coupe). Tous chargés par `base_operations.html` et dans
  la coque de la PWA.
- **Formulaires** : liste déroulante avec recherche plutôt qu'une rangée de boutons ; ce qui est facultatif (nouveau
  produit, commentaire, note, problème) derrière un interrupteur, pour rester sur l'essentiel (décisions du
  22/12/2026). Choix du produit commun à la vente et à l'envoi : `interface/_choix_produit.html`.
- **Connexion** `users/login.html` : page autonome (sans `base_operations.html`, sans menu), même tête et même
  thème ; voir `users/APP_USER.md`.

## Pages migrées

- **Lot 3.1, responsable technique** : agents (`users/APP_USER.md`) et rapports (`rapports/APP_RAPPORTS.md`).
  Communs ajoutés : `services/liste.py` (`paginer`, 20 par page, liens qui gardent recherche et filtres) avec
  `interface/_pagination.html`, `interface/_champ.html` (un champ : libellé, aide, erreurs) et
  `interface/_retour.html`.
- **Lot 3.2, ventes** (`finance/APP_FINANCE.md`).
- **Lot 3.3, reste du financier** : dépenses et catégories (`finance/APP_FINANCE.md`), envois
  (`cessions/APP_CESSIONS.md`), historique, mot de passe, menu « Plus ». Communs ajoutés :
  `services/liste.mois_demande`.
- **Historique** `views.historique` (`/historique/`, responsable financier ; `services/historique.py`) : ventes et
  dépenses saisies, leurs corrections (ce qui a changé, avant → après, motif) et annulations, envois (en échec,
  annulés), du plus récent au plus ancien ; onglets Tout, Ventes, Dépenses, Envois (`?genre=`), recherche, 20 par
  page. Chaque ligne montre les valeurs de son moment : l'état d'origine se retrouve en remontant les « avant » de
  l'historique. La reprise du produit des anciennes ventes et les opérations d'engagement n'y figurent pas.
- **Étape 4** : page de connexion (`users/login.html`), page d'un compte sans rôle (`interface/sans_role.html`). Les
  anciens écrans Bootstrap de la finance (liste de toutes les opérations, stock, produits, répartition) sont
  retirés ; `/finance/` mène à l'historique. Seuls les écrans des cultures (hors périmètre) et des engagements (gardés
  tels quels) restent sur l'ancien gabarit `users/templates/base.html`, hors du menu.

## Styles

Construits dans `theme/` (Node sur le poste de développement seulement) : `npm install` une fois, puis `npm run build`
après tout changement de classes dans un gabarit. Les couleurs s'écrivent par leur nom (`text-neutre`…), liste dans [rules/INTERFACE.md](../rules/INTERFACE.md). Le résultat (`static/theme/agro.css` et `static/theme/vendor/` :
police Hanken Grotesk, Font Awesome) est **versionné** : le serveur n'a pas besoin de Node. Une classe Tailwind
ajoutée dans un gabarit n'existe qu'après reconstruction ; écrire les classes en entier, jamais composées à la volée.

Composants communs (`theme/src/agro.css`, mêmes noms que dans `dams`) : `ops-carte`, `ops-titre`, `ops-aide`,
`ops-libelle`, `ops-champ`, `ops-bouton-principal`, `ops-bouton-secondaire`, `ops-pastille` avec `ops-ok`,
`ops-attention`, `ops-info`, `ops-neutre`, `ops-tableau`, `ops-onglet`, `ops-formulaire`. Contrôles de 48 px au moins,
texte de donnée de 14 px au moins.

Les icônes PWA sont pour l'instant celles de `dams`.

## Tests

`interface/tests.py` : arrivée après connexion, accueil de chaque rôle (solde avec ajustement, envoi en échec, rapport
du jour), menu par rôle et « Plus » du financier, compte sans rôle, PWA publique, coque construite et versionnée,
historique (contenu sans la reprise, valeurs de chaque moment, onglets, recherche, accès), changement du mot de
passe.
