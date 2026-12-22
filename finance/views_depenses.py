"""Dépenses du champ (interface téléphone, lot 3.3) : liste, dépense sur un écran, détail avec historique, correction
(modification tracée), annulation avec motif. Réservé au responsable financier."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.formats import number_format
from django.views.decorators.http import require_POST

from finance.forms import ExpenseForm
from finance.models import Categorie
from finance.services import annuler_operation, depenses, modifier_operation, mois_des_depenses, totaux
from finance.views import finance_requise
from interface.services.liste import mois_demande, paginer


def _depense(pk):
    """Une dépense saisie au champ ; une vente ou une opération d'engagement donne 404."""
    return get_object_or_404(depenses(), pk=pk)


@finance_requise
def depense_list(request):
    recherche = request.GET.get('q', '').strip()
    mois = mois_demande(request.GET.get('mois'))
    categories = Categorie.objects.filter(operations__operation_type__in=('depense', 'stock')).distinct().order_by('nom')
    categorie = categories.filter(pk=request.GET.get('categorie')).first() \
        if (request.GET.get('categorie') or '').isdigit() else None
    liste = depenses(recherche, mois, categorie)
    page, parametres = paginer(request, liste)
    return render(request, 'finance/depenses/list.html', {
        'page': page,
        'parametres': parametres,
        'recherche': recherche,
        'mois': mois,
        'mois_possibles': mois_des_depenses(),
        'categorie': categorie,
        'categories': categories,
        'total': totaux(liste)['depenses'],
        'a_des_depenses': depenses().exists(),
    })


@finance_requise
def depense_create(request):
    form = ExpenseForm(request.POST or None, initial={'operation_date': timezone.localdate()})
    if request.method == 'POST' and form.is_valid():
        depense = form.save()
        montant = number_format(depense.amount, 0, force_grouping=True)
        messages.success(request, f"Dépense enregistrée : {depense.label}, {montant} F.")
        return redirect('depense_list')
    return render(request, 'finance/depenses/form.html', {'form': form})


@finance_requise
def depense_detail(request, pk):
    depense = _depense(pk)
    return render(request, 'finance/depenses/detail.html', {
        'depense': depense,
        'historique': depense.historique.select_related('utilisateur'),
    })


@finance_requise
def depense_update(request, pk):
    """Corriger une dépense : on la modifie, l'historique garde l'avant et l'après."""
    depense = _depense(pk)
    if depense.est_annulee:
        messages.error(request, "Cette dépense est annulée : elle ne se corrige plus.")
        return redirect('depense_detail', pk=depense.pk)
    form = ExpenseForm(request.POST or None, instance=depense)
    if request.method == 'POST' and form.is_valid():
        try:
            change = modifier_operation(operation=depense, form=form, utilisateur=request.user,
                                        motif=form.cleaned_data.get('motif', ''))
        except ValidationError as erreur:
            messages.error(request, ' '.join(erreur.messages))
            return redirect('depense_detail', pk=depense.pk)
        messages.success(request, "Dépense corrigée : l'ancienne valeur reste dans l'historique."
                         if change else "Rien n'a changé.")
        return redirect('depense_detail', pk=depense.pk)
    return render(request, 'finance/depenses/form.html', {'form': form, 'depense': depense})


@finance_requise
@require_POST
def depense_annuler(request, pk):
    """Annuler une dépense fausse : elle reste visible, barrée, et ne compte plus."""
    depense = _depense(pk)
    try:
        annuler_operation(operation=depense, utilisateur=request.user, motif=request.POST.get('motif', ''))
        messages.success(request, "Dépense annulée : elle reste visible et ne compte plus.")
    except ValidationError as erreur:
        messages.error(request, ' '.join(erreur.messages))
    return redirect('depense_detail', pk=depense.pk)
