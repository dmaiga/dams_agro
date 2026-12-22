"""Pagination des listes de l'interface téléphone (agents, rapports), affichée par `interface/_pagination.html`."""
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
