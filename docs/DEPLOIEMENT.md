# Jour du déploiement

> Profil : DevOps. Régime : opérationnel (éditable, tenu à jour à chaque déploiement).

Procédure pour mettre en production l'état de `main` après l'étape 5 de la [feuille de route](ROADMAP.md) : nouvelle
interface, API `/api/v1/` avec clé, passage de SQLite à PostgreSQL. `dams` et `dams_agro` se déploient **ensemble** :
un `dams` récent lit `/api/v1/`, absent d'un ancien `dams_agro` ; un `dams_agro` récent exige une clé qu'un ancien
`dams` n'envoie pas.

## 0. Hébergement
cPanel de LWS : application Python servie par Apache et Passenger, sur un sous-domaine d'un domaine qui héberge
d'autres applications. Le serveur web, le certificat HTTPS et le démarrage de l'application se règlent dans cPanel
(« Setup Python App »), hors de ce dépôt. HTTPS oui ; **pas de HSTS**.

## 1. La veille
1. Relever l'état de la production : nombre d'opérations, total des ventes et des dépenses affichés à l'accueil du
   responsable financier ; ils serviront de témoin.
2. Préparer le `.env` de production des deux dépôts, à partir de `.env.example` :
   - `dams_agro` : `DEBUG=False`, `SECRET_KEY` neuve (50 caractères au moins), `ALLOWED_HOSTS` (le domaine) et
     `CSRF_TRUSTED_ORIGINS` (`https://<domaine>`), `DB_*` de la base PostgreSQL, `DAMS_DISTRIBUTION_API_KEY`,
     `DAMS_DISTRIBUTION_CESSIONS_URL` (adresse de `POST /api/cessions/` de `dams`), `DAMS_DISTRIBUTION_OUTBOUND_API_KEY` ;
   - `dams` : `API_URL` (racine de `dams_agro`), la même `DAMS_DISTRIBUTION_API_KEY`, `DAMS_CHAMPS_API_KEY` égale à
     `DAMS_DISTRIBUTION_OUTBOUND_API_KEY`.
3. Créer sur le serveur PostgreSQL un **compte dédié** et la base, puis donner au compte le droit de créer des bases
   s'il doit lancer les tests :
   `CREATE ROLE dams_agro LOGIN PASSWORD '…';` puis `CREATE DATABASE dams_agro OWNER dams_agro ENCODING 'UTF8' TEMPLATE template0;`
4. Répétition sur une **copie** de la base de production (jamais sur l'original) :
   1. copier le fichier SQLite de production sur le poste de travail ;
   2. lui appliquer les migrations en attente (`finance` 0011 à 0016, `cessions` 0003 à 0005, `rapports` 0005) :
      `DB_ENGINE=sqlite SQLITE_PATH=copie.sqlite3 python manage.py migrate` ;
   3. la migrer vers une base PostgreSQL d'essai : `python scripts/migrer_vers_postgresql.py --source copie.sqlite3` ;
      le script doit finir par « Migration vérifiée » (enregistrements comparés un à un, totaux d'argent justes) ;
   4. comparer les totaux de l'accueil avec le témoin du point 1 ; noter la durée de l'opération.

## 2. Le jour J
1. Prévenir les utilisateurs ; arrêter les deux applications (plus aucune saisie).
2. Sauvegarder le fichier SQLite de production tel quel, hors du serveur : c'est le retour arrière.
3. Mettre le code à jour : `main` des deux dépôts, puis `pip install -r requirements.txt` dans l'environnement virtuel
   de l'application cPanel (« Setup Python App » en donne la commande d'activation).
4. Base de `dams_agro` :
   1. migrations en attente appliquées sur le fichier SQLite : `DB_ENGINE=sqlite SQLITE_PATH=<fichier> python manage.py migrate` ;
   2. migration vers PostgreSQL : `python scripts/migrer_vers_postgresql.py --source <fichier>` ; s'arrêter si elle ne
      finit pas par « Migration vérifiée » ;
   3. `.env` de production en place (sans `DB_ENGINE`), `python manage.py migrate` (rien à appliquer), `python
      manage.py check --deploy`.
5. `python manage.py collectstatic --noinput` dans les deux dépôts.
6. Redémarrer `dams` puis `dams_agro` depuis cPanel (« Setup Python App », Restart).

## 3. Vérifications après le démarrage
1. `GET /health` de `dams_agro` : 200.
2. Sans clé, `GET /api/v1/dashboard/` : 403 ; les pages « DAMS AGRO » de `dams` s'affichent (la clé passe).
3. Connexion du responsable financier : accueil, totaux égaux au témoin (le solde inclut l'ajustement interne).
4. Une vente d'essai saisie, corrigée (motif) puis annulée ; elle apparaît dans l'historique, et le total revient.
5. Un envoi d'essai : il part vers `dams` (« Parti ») ; l'annuler ensuite.
6. Connexion du responsable technique : rapports et agents visibles ; installation de l'application sur un téléphone
   (HTTPS obligatoire).

## 4. Sauvegardes, à mettre en place le jour même
1. Planifier chaque jour, dans les tâches cron de cPanel : `python scripts/sauvegarder_base.py --verifier`
   (pg_dump, restauration vérifiée dans une base temporaire, 30 dernières gardées).
2. Copier chaque jour le dossier `SAUVEGARDE_DOSSIER` hors de la machine (règle 3-2-1 : trois copies, deux supports, une
   hors site).
3. Restaurer une fois à la main une sauvegarde sur un autre poste et mesurer le temps : c'est le RTO ; l'écart entre
   deux sauvegardes est le RPO. Les inscrire dans [SECURITY.md](architecture/SECURITY.md), section 8.

## 5. Retour arrière
Avant toute nouvelle saisie dans PostgreSQL : remettre le code précédent, le `.env` précédent et le fichier SQLite
sauvegardé au point 2.2 ; redémarrer. Après des saisies dans PostgreSQL, ne pas revenir en arrière : corriger en avant
(les données nouvelles n'existent que dans PostgreSQL).

## 6. Après le déploiement
Inscrire la date, la durée et les écarts éventuels au [journal des incidents](JOURNAL_INCIDENTS.md) s'il y en a eu, et
cocher la case correspondante de la [feuille de route](ROADMAP.md).
