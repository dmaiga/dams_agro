"""Balises de l'interface téléphone : `{% menu_operations as menu %}` et `{% static_v 'interface/pwa.js' %}`.

`static_v` ajoute à l'adresse d'un fichier statique une empreinte de son contenu (`?v=1a2b3c4d`) : sans elle, un
navigateur peut garder l'ancienne version d'un script après une mise à jour (repris de dams)."""
import hashlib
from functools import lru_cache

from django import template
from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


@register.simple_tag(takes_context=True)
def menu_operations(context):
    """Menu de l'interface téléphone pour la page affichée (voir interface/services/menu.py)."""
    from interface.services.menu import menu
    request = context.get('request')
    return menu(request) if request is not None else None


def _empreinte_brute(chemin):
    trouve = finders.find(chemin)
    if not trouve:
        return ''
    with open(trouve, 'rb') as fichier:
        return hashlib.sha256(fichier.read()).hexdigest()[:8]


_empreinte_memo = lru_cache(maxsize=None)(_empreinte_brute)


@register.simple_tag
def static_v(chemin):
    version = _empreinte_brute(chemin) if settings.DEBUG else _empreinte_memo(chemin)
    return f"{static(chemin)}?v={version}" if version else static(chemin)


@register.simple_tag
def quantite_unite(produit, quantite):
    """« 10 unités », « 16 kg » : {% quantite_unite cession.produit cession.quantite %}."""
    return produit.quantite_avec_unite(quantite)
