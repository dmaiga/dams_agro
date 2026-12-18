# Sécurité

> Profil : Sécurité. Régime : vivant. Instance du référentiel de sécurité et de résilience : chaque point a un statut OK, KO, N/A (raison) ou à évaluer (condition de révision).

## 1. Classification des données
- Comptes (`users.User`) et agents (`users.Agent`) : nom, téléphone. Confidentiel.
- Finance du champ, engagements, cessions : Interne.
- Cultures et rapports : Interne.

## 2. Sécurité applicative
- Contrôle de rôle sur les vues `engagements` et `cessions` : OK.
- Contrôle de rôle sur les vues `finance` : KO (seulement `login_required`).
- Contrôle du propriétaire sur `production_update` : KO.
- Autres points du référentiel : à évaluer.

## 3. Accès et exposition
- `/api/engagements/` protégé par clé API (`X-Api-Key`, comparaison à temps constant) : OK.
- Autres endpoints `/api/` en lecture : KO, aucune authentification.
- `DEBUG` désactivé par défaut : OK.

## 4. Gestion et rotation des secrets
- Secrets lus depuis `.env`, exclu du dépôt : OK.
- `SECRET_KEY` avec valeur de repli écrite dans le code : KO.
- Rotation des clés API partagées avec `dams` : à évaluer.

## 5. Conformité légale
<à renseigner>

## 6. Détection et audit
<à renseigner>

## 7. Tests de sécurité automatisés
- Tests de permissions : seulement sur `cessions`. KO pour les autres apps.

## 8. Chiffrement et sauvegardes
Sauvegardes et reprise : copies 3-2-1, restauration testée, RTO et RPO mesurés (« non mesuré » tant qu'ils ne le sont pas).
- Base SQLite locale : sauvegarde à évaluer quand l'hébergement sera renseigné. RTO et RPO non mesurés.

## 9. Registre des failles connues
Statut : ouverte, acceptée (avec responsable et échéance), corrigée.
- API en lecture sans authentification : ouverte.
- Vues `finance` sans contrôle de rôle : ouverte.
- `SECRET_KEY` de repli dans le code : ouverte.
