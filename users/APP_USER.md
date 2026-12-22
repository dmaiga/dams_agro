# App : `users`

## Rôle

Authentification et gestion des ressources humaines de la ferme DAMS.
Fournit le modèle `User` (login par téléphone) et le modèle `Agent`
(ressource opérationnelle suivie dans les autres apps).

---

## Modèles

### `User` — compte de connexion

Authentification par numéro de téléphone (pas de username).

| Champ          | Type      | Notes                                         |
|----------------|-----------|-----------------------------------------------|
| `phone_number` | CharField | Identifiant unique de connexion               |
| `first_name`   | CharField | Prénom                                        |
| `last_name`    | CharField | Nom                                           |
| `type_user`    | CharField | Type de compte (superviseur, responsable financier, etc.) |
| `is_staff`     | BooleanField | Accès admin Django                          |
| `is_superuser` | BooleanField | Droits complets                             |
| `is_active`    | BooleanField | Compte actif                                |

**Relations inverses issues des autres apps :**
- `agents` → Agent supervisés (`related_name="agents"` sur Agent.superviseur)
- `rapports` → RapportJournalier créés
- `fiches_culture` → FicheCulture créées
- `demandes_culture` → (deprecated, remplacé par `fiches_culture`)

**Gestionnaire personnalisé :** `UserManager`
- `create_user(phone_number, password, ...)` — validation + hash du mot de passe
- `create_superuser(...)` — idem + `is_staff=True`, `is_superuser=True`

---

### `Agent` — ressource opérationnelle

Représente les agents de terrain suivis par un superviseur.
N'a pas de compte de connexion — est une FK dans les autres apps.

| Champ        | Type      | Notes                                          |
|--------------|-----------|------------------------------------------------|
| `superviseur`| FK User   | `related_name="agents"` — propriétaire         |
| `prenom`     | CharField |                                                |
| `nom`        | CharField |                                                |
| `telephone`  | CharField | blank                                          |
| `actif`      | BooleanField | Default True — les inactifs restent historisés |
| `note`       | TextField | blank                                          |
| `created_at` | DateTimeField | auto                                       |

**Relations inverses :**
- `participations` → ParticipationAgent (rapports)

---

## Isolation des données

Les pages des agents sont réservées au responsable technique : `users.acces.technique_requise` (connexion, puis
403 pour tout compte qui n'est pas `superviseur`), aussi employé par `rapports`.

Chaque superviseur ne voit et ne peut assigner que ses propres agents :
```python
Agent.objects.filter(superviseur=request.user, actif=True)
```
Modifier l'agent d'un autre superviseur donne 404.

## Écrans (interface téléphone, lot 3.1)

- **Liste** `agent_list` (`/users/agents/`) : recherche (`?q=`, prénom, nom, téléphone), onglets Actifs (par défaut),
  Inactifs, Tous (`?statut=`), 20 par page ; `services.agents_du_superviseur`.
- **Ajout et modification** `agent_create`, `agent_update` : prénom, nom, téléphone (`agent_form.html`). Un agent
  ajouté est actif ; la note n'est plus demandée (champ gardé en base).
- **Désactiver, réactiver** `agent_activer` (POST, `actif=0` ou `1`) : action à part sur la fiche, avec une
  confirmation avant de désactiver (décision du 22/12/2026).

---

## Authentification

- Login via `phone_number` + `password`, page `users/login.html` (interface téléphone, thème Antarès, sans menu ;
  page de démarrage de la PWA ; œil pour afficher le mot de passe, `interface/voir-mot-de-passe.js` repris de
  `dams`). Après la connexion : la page demandée (`?next=`, seulement si elle est sur ce site), sinon l'accueil
  selon le rôle. Erreur : « Numéro de téléphone ou mot de passe incorrect. »
- `AUTHENTICATION_BACKENDS` utilise `phone_number` comme USERNAME_FIELD
- Les mots de passe sont hashés via le système Django standard

---

## Formulaires

| Formulaire  | Champs                          | Usage                         |
|-------------|---------------------------------|-------------------------------|
| `LoginForm` | phone_number, password          | Connexion                     |
| `AgentForm` | prenom, nom, telephone | Création / modification agent (libellés en français, téléphone facultatif) |

---

## Règles métier

1. Le numéro de téléphone est l'identifiant unique de connexion.
2. Chaque agent appartient à un seul superviseur (`superviseur` FK non-null).
3. Les agents inactifs (`actif=False`) restent dans l'historique mais
   n'apparaissent plus dans les formulaires de saisie.
4. Les mots de passe sont stockés hashés — jamais en clair.
5. Toutes les autres apps utilisent `Agent` comme référence opérationnelle.

## Tests

`users/tests.py` : connexion (thème, accueil, page demandée, adresse extérieure ignorée, mauvais mot de passe, déjà
connecté) ; accès par rôle, isolation (lecture et écriture), liste par statut et recherche, ajout rattaché au
compte connecté, nom obligatoire, modification (l'agent reste actif), désactivation puis réactivation, isolation de
la désactivation.
