"""Finance du champ : contrôle d'accès du responsable financier, catégories des dépenses, ancienne adresse de la
liste des opérations. Les ventes et les dépenses ont leurs écrans (views_ventes.py, views_depenses.py) ; l'historique
est dans l'interface (interface/services/historique.py)."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.shortcuts import redirect, render

from finance.forms import USAGES_DEPENSE, CategorieForm
from finance.models import Categorie


def finance_requise(vue):
    """Pages de la finance : responsable financier connecté ; un superviseur est refusé (403), même par l'URL."""

    @login_required
    @wraps(vue)
    def enveloppe(request, *args, **kwargs):
        if request.user.est_superviseur:
            raise PermissionDenied
        return vue(request, *args, **kwargs)

    return enveloppe


@finance_requise
def category_list(request):
    """Catégories des dépenses (menu « Plus ») : celles proposées à la saisie d'une dépense, et l'ajout d'une
    nouvelle. Les catégories de revenus sont listées à part (aucune vente n'en a)."""
    form = CategorieForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        categorie = form.save()
        messages.success(request, f"Catégorie « {categorie.nom} » ajoutée.")
        return redirect('category_list')
    categories = Categorie.objects.annotate(nb_operations=Count('operations')).order_by('nom')
    return render(request, 'finance/categories/list.html', {
        'form': form,
        'proposees': [c for c in categories if c.usage_type in USAGES_DEPENSE],
        'autres': [c for c in categories if c.usage_type not in USAGES_DEPENSE],
    })


@finance_requise
def operation_list(request):
    """Ancienne liste de toutes les opérations (/finance/) : remplacée par l'historique."""
    return redirect('historique')
