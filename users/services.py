"""Agents du responsable technique : recherche et filtre de la liste."""
from django.db.models import Q

# Onglets de la liste des agents : valeur de `?statut=`, libellé. Le premier est celui par défaut.
STATUTS_AGENT = (
    ('actifs', "Actifs"),
    ('inactifs', "Inactifs"),
    ('tous', "Tous"),
)


def agents_du_superviseur(superviseur, recherche='', statut='actifs'):
    """Agents de `superviseur` seulement, triés par nom ; `recherche` porte sur le prénom, le nom et le téléphone.

    Un statut inconnu vaut « actifs »."""
    agents = superviseur.agents.all().order_by('nom', 'prenom')
    if statut == 'inactifs':
        agents = agents.filter(actif=False)
    elif statut != 'tous':
        agents = agents.filter(actif=True)
    for mot in recherche.split():
        agents = agents.filter(Q(prenom__icontains=mot) | Q(nom__icontains=mot) | Q(telephone__icontains=mot))
    return agents
