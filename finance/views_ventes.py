"""Ventes du champ (interface téléphone, lot 3.2) : liste, vente sur un écran, détail avec historique, correction
(modification tracée), annulation avec motif. Réservé au responsable financier."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.formats import number_format
from django.views.decorators.http import require_POST

from cessions.models import ProduitAgricole
from finance.forms import VenteForm
from finance.services import annuler_operation, modifier_operation, mois_des_ventes, totaux, ventes
from finance.views import finance_requise
from interface.services.liste import mois_demande, paginer


def _vente(pk):
    """Une vente (revenu saisi au champ) ; une avance d'engagement ou une dépense donne 404."""
    return get_object_or_404(ventes(), pk=pk)


def _produits_connus():
    return ProduitAgricole.objects.order_by('nom')


@finance_requise
def vente_list(request):
    recherche = request.GET.get('q', '').strip()
    mois = mois_demande(request.GET.get('mois'))
    liste = ventes(recherche, mois)
    page, parametres = paginer(request, liste)
    return render(request, 'finance/ventes/list.html', {
        'page': page,
        'parametres': parametres,
        'recherche': recherche,
        'mois': mois,
        'mois_possibles': mois_des_ventes(),
        'total': totaux(liste)['revenus'],
        'a_des_ventes': ventes().exists(),
    })


@finance_requise
def vente_create(request):
    form = VenteForm(request.POST or None, initial={'operation_date': timezone.localdate()})
    if request.method == 'POST' and form.is_valid():
        vente = form.save()
        montant = number_format(vente.amount, 0, force_grouping=True)
        messages.success(request, f"Vente enregistrée : {vente.produit_vendu.nom_affiche}, {montant} F.")
        return redirect('vente_list')
    return render(request, 'finance/ventes/form.html', {'form': form, 'produits': _produits_connus()})


@finance_requise
def vente_detail(request, pk):
    vente = _vente(pk)
    return render(request, 'finance/ventes/detail.html', {
        'vente': vente,
        'historique': vente.historique.select_related('utilisateur'),
    })


@finance_requise
def vente_update(request, pk):
    """Corriger une vente : on la modifie, l'historique garde l'avant et l'après."""
    vente = _vente(pk)
    if vente.est_annulee:
        messages.error(request, "Cette vente est annulée : elle ne se corrige plus.")
        return redirect('vente_detail', pk=vente.pk)
    form = VenteForm(request.POST or None, instance=vente)
    if request.method == 'POST' and form.is_valid():
        try:
            change = modifier_operation(operation=vente, form=form, utilisateur=request.user,
                                        motif=form.cleaned_data.get('motif', ''))
        except ValidationError as erreur:
            messages.error(request, ' '.join(erreur.messages))
            return redirect('vente_detail', pk=vente.pk)
        messages.success(request, "Vente corrigée : l'ancienne valeur reste dans l'historique."
                         if change else "Rien n'a changé.")
        return redirect('vente_detail', pk=vente.pk)
    return render(request, 'finance/ventes/form.html', {'form': form, 'vente': vente, 'produits': _produits_connus()})


@finance_requise
@require_POST
def vente_annuler(request, pk):
    """Annuler une vente fausse : elle reste visible, barrée, et ne compte plus."""
    vente = _vente(pk)
    try:
        annuler_operation(operation=vente, utilisateur=request.user, motif=request.POST.get('motif', ''))
        messages.success(request, "Vente annulée : elle reste visible et ne compte plus.")
    except ValidationError as erreur:
        messages.error(request, ' '.join(erreur.messages))
    return redirect('vente_detail', pk=vente.pk)
