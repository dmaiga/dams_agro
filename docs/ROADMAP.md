# Feuille de route

> Profil : tous. Régime : vivant. Seul document avec des cases à cocher.

Constats et détails : [audit du 18/12/2026](audits/AUDIT_2026-12-18.md). Décisions : [JOURNAL_DECISIONS.md](JOURNAL_DECISIONS.md).

Ordre de traitement : chaque étape se termine (code, tests, documentation des deux dépôts) avant la suivante. Une case « décision » se tranche avec le propriétaire avant de coder.

## En cours
Étapes 1 et 2 terminées le 21/12/2026 ; étape 3 (interface téléphone) terminée le 22/12/2026, lots 3.0 à 3.3. Étape 4 terminée le 22/12/2026 (engagements gardés tels quels). Socle fait le 22/12/2026. Étape 5 faite le 22/12/2026 en local (PostgreSQL, performance) ; reste la mise en production, guidée par [DEPLOIEMENT.md](DEPLOIEMENT.md). Base locale migrée le 22/12/2026 (`finance` 0011 à 0016, `cessions` 0003 et 0004 ; sauvegardes `db_avant_migration_2026-12-22.sqlite3` et `db_avant_etape4_2026-12-22.sqlite3`) : ventes 1 027 100 (65 ventes reliées à 7 produits), dépenses 1 133 200 au moment de la migration ; la même suite reste à appliquer à la base de production, avant de déployer `dams` (pages Produits et Agents retirées).

## Étape 1 — Cession informative (relie les deux applications)
- [x] `dams` : lots de « Champ DAMS » (société du groupe) hors dettes, lots à payer, factures attendues et signaux ; paiement refusé ; prix gardé pour la marge
- [x] Même règle de prix de cession des deux côtés (`> 0`)
- [x] Décision : exception à la règle de `dams` « on ne touche pas à `analyse_champ` » pour ce seul point (21/12/2026)
- [x] `dams` : KPI Direction, valeur envoyée affichée à part, « pour information », non additionnée au chiffre d'affaires du champ
- [x] `dams_agro` : bouton « Renvoyer » pour un envoi en échec ; erreur écrite en clair dans la liste, aussi sur téléphone
- [x] `dams_agro` et `dams` : annuler un envoi (lot intact : retiré dans `dams` ; cession jamais reçue : annulée côté champ ; lot déjà servi : refus, la distribution corrige la quantité reçue)
- [x] Le gestionnaire de stock de `dams` est prévenu de chaque envoi et vérifie la quantité arrivée (décision du 21/12/2026)
- [x] `APP_CESSIONS.md` réaligné ; mention « dépôt figé, non modifiable » retirée de `dams` (`docs/api/README.md`, `rules/CONVENTIONS.md`, architecture)
- [x] Produit relié une fois pour toutes : correspondance « Produits du champ » dans `dams`, produit nouveau créé « à classer » (décision du 21/12/2026) ; le champ crée un nouveau produit depuis le formulaire d'envoi

## Étape 2 — Opérations simples à corriger (décision du 21/12/2026)
- [x] Données de production évaluées le 21/12/2026 (SQLite, 181 opérations, 3 corrections, aucune opération de stock ni engagement)
- [x] Opération n° 73 « Vente de maïs » : montant corrigé de 21 000 gardé avec la quantité 127, prix unitaire inconnu (décision du 21/12/2026)
- [x] Données : les transports n° 96 et n° 114 passent de revenus à dépenses (décision du 21/12/2026)
- [x] Une dépense se saisit par son montant, quantité et prix facultatifs (décision du 21/12/2026)
- [x] L'ajustement du solde n'est plus exposé à `dams` par l'API (décision du 21/12/2026) ; il reste dans l'admin Django, pour le seul superadministrateur
- [x] Une opération se modifie (quantité, prix, date, libellé), montant toujours recalculé, historique de chaque modification
- [x] Annulation avec motif, ligne gardée et barrée ; suppression de `corrects_operation`, `CorrectionForm`, `real_amount`
- [x] Migration : chaque correction existante reportée dans son opération d'origine et inscrite à l'historique
- [x] Totaux en simples sommes, identiques entre le web et `/api/dashboard/` (fin du double comptage)
- [x] Contrôle de rôle sur toutes les vues `finance` ; tests de `finance`

## Étape 3 — Interface téléphone (PWA), d'après `docs/design/maquette/` (décisions du 21/12/2026)
Sans la partie cultures, sans unité affichée, sans stock ni répartition entre les agents. Effort estimé : 10 jours.
- [x] Argent payé par la distribution pour le champ : catégorie de dépense « Engagé pour CHAMP » dans `dams`, sans remboursement (engagements inchangés)
- [x] 3.0 Socle PWA (2,5 j) : Tailwind + DaisyUI construits comme dans `dams` (thème Antarès), gabarit téléphone avec barre du bas par rôle et menu « Plus », messages, manifeste, service worker limité à la coque, page hors ligne
- [x] 3.1 Responsable technique (2 j) : accueil « À faire » (rapport du jour), agents (liste, ajout, modification), rapport du jour, liste et détail des rapports ; pages réservées au responsable technique, tests de `rapports` et des agents
- [x] 3.2 Ventes (2,5 j) : liste de produits unique (`ProduitAgricole`, remplie à partir des ventes existantes, nouveau produit possible), vente sur un écran (produit, prix unitaire, quantité, commentaire), liste des ventes, correction (modification avec historique), reprise des 70 ventes en texte libre (65 après l'étape 2, toutes reliées à un produit) ; produits en « unité » et noms en minuscules (décision du 22/12/2026)
- [x] 3.3 Reste du financier (3 j) : dépense sur un écran avec les catégories de la production, envois (reprise de l'étape 1), historique, accueil (solde avec l'ajustement, « À faire »), menu « Plus » ; liste et correction des dépenses, catégories (ajout), changement du mot de passe

## Étape 4 — Élaguer
- [x] Décision : engagements et remboursements gardés tels quels, sans écran dans l'interface téléphone ; `dams` s'en sert encore (22/12/2026)
- [x] Retirer ce qui ne sert pas, après l'étape 3 : opérations de stock, `finance.Produit` et répartition par agent (`ProductionAgent`), jamais utilisés en production (pas de stock du champ, décision du 21/12/2026) ; catégories « les deux » et « stock » ; anciens écrans Bootstrap de la finance (`/finance/` mène à l'historique ; un compte sans rôle a sa page) ; pages Produits et Agents de `analyse_champ` dans `dams` (autorisé le 22/12/2026). Fait le 22/12/2026, migration `finance` 0016
- [x] Page de connexion dans l'interface téléphone (thème Antarès, comme la page de connexion de `dams`), à la place de l'ancien gabarit Bootstrap (`users/templates/base_auth.html`, retiré) ; retour à la page demandée après connexion (demande du 22/12/2026)
- [x] App `cultures` : hors périmètre (décision du 21/12/2026), code et données gardés tant que `dams` lit `/api/cultures/`
- [x] Retouches des formulaires (22/12/2026) : listes déroulantes avec recherche, interrupteurs (nouveau produit, commentaire, note, problème), motif obligatoire des corrections, prix de cession conseillé, rapport en 3 étapes sans résultat, agent créé avec prénom, nom, téléphone et désactivation confirmée, œil sur tous les mots de passe
- [x] Engagements et cultures retirés le 23/12/2026 (apps, écrans, API, tables par `finance/0017`), avec l'ancien gabarit Bootstrap : jamais utilisés en production, `dams` ne s'en sert plus.

## Socle (en parallèle, au fil de l'eau)
- [x] Endpoints `/api/` authentifiés par clé, lectures comprises ; `dams` envoie la clé (22/12/2026)
- [x] Tests sur `cultures`, `engagements` (`rapports` et agents faits au lot 3.1) ; écritures des engagements atomiques
- [x] `APP_FINANCE.md` et `APP_ENGAGEMENTS.md` réalignés ; renvois des `APP_*.md` vers `CLAUDE.md` et `rules/` corrigés ; `SECURITY.md` à jour
- [x] `requirements.txt` en UTF-8 et sur Django 5.2 (dépendances inutilisées retirées) ; lint propre sur tout le dépôt
- [x] `SECRET_KEY` obligatoire hors développement ; base de production : SQLite (décision du 22/12/2026) ; `.env.example`
- [x] Paramètres du projet dans [CONVENTIONS](../rules/CONVENTIONS.md) : type, criticité, supervision (`/health`) ; hébergement : cPanel de LWS, Apache et Passenger (22/12/2026), HTTPS sans HSTS, `check --deploy` propre

- [x] API versionnée `/api/v1/`, schéma OpenAPI généré et vérifié (`docs/api/openapi.yaml`), JSON seulement (22/12/2026)
- [x] Contrôles locaux : `scripts/ci_locale.py`, crochets pre-commit et pre-push (22/12/2026)

## Étape 5 — PostgreSQL et performance (demande du 22/12/2026)
- [x] PostgreSQL au lieu de SQLite (décision du 22/12/2026, remplace celle du matin) : configuration par variables `DB_*` comme `dams`, base locale `dams_agro` créée et branchée (compte `dams` en local, faute de droit de créer un compte ; **compte dédié en production**), psycopg 3 dans `requirements.txt`
- [x] Script de migration des données SQLite → PostgreSQL (`scripts/migrer_vers_postgresql.py` : export, chargement, compteurs d'identifiants recalés, 923 enregistrements comparés un à un, totaux d'argent vérifiés) ; base locale migrée le 22/12/2026
- [x] Tests sur PostgreSQL (137 tests ; un bug de verrou invisible sous SQLite trouvé et corrigé) ; sauvegarde `scripts/sauvegarder_base.py` (`pg_dump`, restauration vérifiée table par table)
- [x] Optimisation et performance de l'ORM : 30 pages et adresses mesurées ; N+1 du rapport du jour corrigé (5 → 15 requêtes avec 2 → 12 agents, désormais 3), tableau de bord des envois et totaux calculés par la base en une requête, dernier prix de vente par `DISTINCT ON`, pagination des responsables techniques triée, index sur les envois en échec et les rapports par technicien ; API entre 40 et 60 ms sur les vraies données
- [x] Garde-fou : `dams_champs/test_performance.py` mesure chaque page et adresse avec 2 puis 12 lignes et échoue si le nombre de requêtes augmente
- [ ] Mise en production des deux dépôts ensemble : procédure du jour J dans [DEPLOIEMENT.md](DEPLOIEMENT.md) (répétition sur une copie de la base, migration vers PostgreSQL vérifiée, sauvegardes planifiées et copiées hors du serveur, retour arrière)

## Reporté
Rien.
