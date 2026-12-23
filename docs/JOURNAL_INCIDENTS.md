# Journal d'incidents

> Profil : DevOps. Régime : journal (ajout seul, sauf le compteur n et les règles actives).

Index de toutes les erreurs : développement, outillage, production. Une erreur de développement, même mineure, est un incident, sans post-mortem. Le journal démarre vide.

## Comment écrire
- Ajouter la ligne au moment de l'erreur, pas en fin de session.
- Format d'une ligne : `date | motif | symptôme | cause | correctif | n`
- `motif` : identifiant court en kebab-case. Chercher d'abord le motif existant : s'il existe, incrémenter `n` au lieu de créer une ligne.
- Une cellule ne contient jamais le caractère `|` : écrire « pipe » ou décrire la commande.
- En écrivant une ligne, ajouter une règle active d'une ligne (« ne pas faire X, faire Y ») s'il n'y en a pas déjà une pour ce motif.
- Promotion : à `n = 3`, la règle passe dans rules/CONVENTIONS.md, section « Règles promues », écrite sans date avec un lien vers la ligne, la ligne est marquée « promu » et la règle active est retirée d'ici. Incident de sécurité ou de perte de données : promu dès la première occurrence.
- Incident de production : en plus, un post-mortem daté dans docs/audits/, sans coupable, et une ligne ici qui y renvoie.

## Règles actives
- verrou-jointure-postgresql : ne pas verrouiller avec select_for_update() une requête qui joint une relation facultative ; écrire select_for_update(of=('self',)).
- encodage-windows-sous-processus : sous Windows, lancer un sous-processus Python qui écrit un fichier avec `PYTHONUTF8=1`, sinon il écrit en cp1252.
- grep-option-apres-double-tiret : ne pas placer --include après `--` dans grep ; mettre les options avant `--`, le motif juste après.

## Historique
| date | motif | symptôme | cause | correctif | n |
|---|---|---|---|---|---|
| 2026-12-22 | test-echappement-html | test de la liste vide des rapports en échec | apostrophe attendue échappée alors qu'elle est écrite en dur dans le gabarit (seules les variables sont échappées) | texte attendu corrigé dans rapports/tests.py ; 2e fois le 22/12/2026 dans users/tests.py (bouton « Réactiver l’agent ») ; 3e fois le 22/12/2026 dans interface/tests.py (compte sans rôle) ; promu | 3 |
| 2026-12-22 | encodage-windows-sous-processus | export dumpdata de la migration vers PostgreSQL en échec (« charmap codec can't encode ») | sous Windows, dumpdata -o écrit dans l'encodage du système (cp1252) | PYTHONUTF8=1 dans l'environnement des sous-processus de scripts/migrer_vers_postgresql.py | 1 |
| 2026-12-22 | verrou-jointure-postgresql | corriger une vente ou une dépense échoue sur PostgreSQL (« FOR UPDATE ne peut être appliqué sur le côté possiblement NULL d'une jointure externe ») ; invisible sous SQLite | select_for_update() avec select_related sur des relations facultatives (catégorie, produit) | select_for_update(of=('self',)) dans finance.services.modifier_operation ; trouvé par la suite de tests passée sur PostgreSQL | 1 |
| 2026-12-23 | grep-option-apres-double-tiret | recherche des classes Tailwind nommées : « --include=*.html: No such file or directory » | grep lit tout ce qui suit `--` comme motif puis chemins, les options --include comprises | options placées avant `--` | 1 |
