"""Listes de l'interface téléphone (agents, rapports, ventes) : pagination (`interface/_pagination.html`) et filtre
par mois."""
from datetime import date

from django.core.paginator import Paginator

PAR_PAGE = 20


def paginer(request, elements, par_page=PAR_PAGE):
    """Page demandée (`?page=`) de `elements` ; une page absente ou invalide donne la plus proche.

    Renvoie (page, parametres) : `parametres` est la requête sans `page`, pour que les liens Précédent et Suivant
    gardent la recherche et les filtres."""
    page = Paginator(elements, par_page).get_page(request.GET.get('page'))
    parametres = request.GET.copy()
    parametres.pop('page', None)
    return page, parametres.urlencode()


def mois_demande(valeur):
    """`?mois=2026-12` en date du premier du mois ; une valeur absente ou invalide donne None."""
    try:
        annee, mois = valeur.split('-')
        return date(int(annee), int(mois), 1)
    except (AttributeError, ValueError):
        return None
