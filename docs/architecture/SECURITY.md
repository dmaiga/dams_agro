# Sécurité

> Profil : Sécurité. Régime : vivant. Instance du référentiel de sécurité et de résilience : chaque point a un statut OK, KO, N/A (raison) ou à évaluer (condition de révision).

## 1. Classification des données
- Comptes (`users.User`) et agents (`users.Agent`) : nom, téléphone. Confidentiel.
- Finance du champ, engagements, cessions : Interne.
- Cultures et rapports : Interne.

## 2. Sécurité applicative
- Contrôle de rôle sur les vues `engagements` et `cessions` : OK.
- Contrôle de rôle sur les vues `finance` (`finance_requise`) et sur celles du responsable technique, rapports et
  agents (`technique_requise`, données filtrées sur le compte connecté) : OK.
- Contrôle du propriétaire sur `production_update` : N/A (répartition entre agents supprimée le 22/12/2026).
- Écritures liées atomiques (rapport et présences, engagement et opération, remboursement verrouillé) : OK.
- Autres points du référentiel : à évaluer.

## 3. Accès et exposition
- Toute l'API `/api/v1/` protégée par la clé partagée avec `dams` (`X-Api-Key`, comparaison à temps constant,
  `dams_champs/api_cle.py`), sans session : OK (22/12/2026).
- `/health` public, sans donnée (200 ou 503) : OK.
- `DEBUG` désactivé par défaut : OK.
- HTTPS en production (`HTTPS`, actif hors développement) : redirection HTTPS, cookies de session et CSRF sécurisés,
  aucun en-tête de proxy lu (pas de proxy devant Django) : OK. HSTS : N/A, volontairement absent (sous-domaine d'un domaine partagé avec
  d'autres applications, décision du 22/12/2026) ;
  `check --deploy` propre.

## 4. Gestion et rotation des secrets
- Secrets lus depuis `.env`, exclu du dépôt : OK.
- `SECRET_KEY` obligatoire hors développement, démarrage refusé sans elle (50 caractères au moins) : OK.
- Modèle des variables : `.env.example` (versionné, sans valeur secrète) : OK.
- Rotation des clés API partagées avec `dams` : à évaluer.

## 5. Conformité légale
<à renseigner>

## 6. Détection et audit
- `/health` pour une supervision extérieure : OK. Journaux structurés et alertes : à évaluer avec l'hébergement.

## 7. Tests de sécurité automatisés
- Tests de permissions : toutes les apps (rôles, isolation par compte, clé API sur chaque endpoint) : OK.

## 8. Chiffrement et sauvegardes
Sauvegardes et reprise : copies 3-2-1, restauration testée, RTO et RPO mesurés (« non mesuré » tant qu'ils ne le sont pas).
- Base PostgreSQL (22/12/2026) : `scripts/sauvegarder_base.py` (pg_dump, restauration vérifiée table par table dans
  une base temporaire, 30 dernières gardées) : OK en local. Planification quotidienne et copie hors machine (3-2-1) : jour du
  déploiement, [DEPLOIEMENT.md](../DEPLOIEMENT.md) section 4. RTO et RPO non mesurés.

## 9. Registre des failles connues
Statut : ouverte, acceptée (avec responsable et échéance), corrigée.
- API en lecture sans authentification : corrigée (22/12/2026).
- Vues `finance` sans contrôle de rôle : corrigée (21/12/2026).
- `SECRET_KEY` de repli dans le code : corrigée (22/12/2026).
