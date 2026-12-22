"""Envois à DAMS Distribution (interface téléphone, lot 3.3) : liste, envoi sur un écran, détail, renvoi, annulation
puis « refaire ». Réservé au responsable financier. Un envoi faux ne se modifie pas : il s'annule puis se refait."""
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from cessions.forms import CessionForm
from cessions.models import Cession
from cessions.services import annuler_cession, transmettre_cession
from finance.services import prix_de_vente_habituels
from finance.views import finance_requise
from interface.services.liste import paginer

# Onglets de la liste : valeur de `?etat=`, libellé, statuts. Le premier est celui par défaut.
ETATS = (
    ('tous', "Tous", None),
    ('echec', "En échec", (Cession.STATUT_ECHEC, Cession.STATUT_LOCALE)),
    ('partis', "Partis", (Cession.STATUT_TRANSMISE,)),
    ('annules', "Annulés", (Cession.STATUT_ANNULEE,)),
)


def _message_transmission(request, cession, reussi, succes):
    if reussi:
        messages.success(request, succes)
    else:
        messages.warning(
            request,
            f"Envoi enregistré, mais non transmis à DAMS Distribution : "
            f"{cession.derniere_erreur} Utilisez « Renvoyer »."
        )


@finance_requise
def cession_list(request):
    recherche = request.GET.get('q', '').strip()
    etat = request.GET.get('etat', ETATS[0][0])
    statuts = {cle: valeurs for cle, _, valeurs in ETATS}
    if etat not in statuts:
        etat = ETATS[0][0]
    cessions = Cession.objects.select_related('produit')
    if statuts[etat]:
        cessions = cessions.filter(statut__in=statuts[etat])
    for mot in recherche.split():
        cessions = cessions.filter(Q(produit__nom__icontains=mot) | Q(derniere_erreur__icontains=mot))
    page, parametres = paginer(request, cessions)
    return render(request, 'cessions/list.html', {
        'page': page,
        'parametres': parametres,
        'recherche': recherche,
        'etat': etat,
        'etats': [(cle, libelle) for cle, libelle, _ in ETATS],
        'a_des_envois': Cession.objects.exists(),
    })


@finance_requise
def cession_create(request):
    if request.method == 'POST':
        form = CessionForm(request.POST)
        if form.is_valid():
            cession = form.save()
            # L'envoi est acquis localement : l'échec de la transmission ne le remet jamais en cause.
            _message_transmission(request, cession, transmettre_cession(cession),
                                  "Envoi enregistré et transmis à DAMS Distribution.")
            return redirect('cession_detail', pk=cession.pk)
    else:
        # « Refaire » un envoi annulé : le formulaire reprend ses valeurs, date comprise.
        initial = {'date_cession': timezone.localdate()}
        depuis = Cession.objects.filter(pk=request.GET.get('depuis')).first() \
            if (request.GET.get('depuis') or '').isdigit() else None
        if depuis is not None:
            initial.update({'produit': depuis.produit_id, 'quantite': depuis.quantite,
                            'prix_cession': depuis.prix_cession, 'date_cession': depuis.date_cession})
        form = CessionForm(initial=initial)
    return render(request, 'cessions/form.html', {'form': form, 'prix_habituels': prix_de_vente_habituels()})


@finance_requise
def cession_detail(request, pk):
    return render(request, 'cessions/detail.html', {
        'cession': get_object_or_404(Cession.objects.select_related('produit'), pk=pk),
    })


@finance_requise
@require_POST
def cession_renvoyer(request, pk):
    cession = get_object_or_404(Cession, pk=pk)
    if not cession.peut_etre_renvoyee:
        messages.info(request, "Cet envoi n'est pas à renvoyer.")
    else:
        _message_transmission(request, cession, transmettre_cession(cession), "Envoi transmis à DAMS Distribution.")
    return redirect('cession_detail', pk=cession.pk)


@finance_requise
@require_POST
def cession_annuler(request, pk):
    cession = get_object_or_404(Cession, pk=pk)
    annulee, message = annuler_cession(cession)
    if annulee:
        messages.success(request, message)
        # « Annuler puis renvoyer » : on rouvre l'envoi avec ses valeurs, à corriger.
        if request.POST.get('refaire'):
            return redirect(f"{redirect('cession_create').url}?depuis={cession.pk}")
    else:
        messages.error(request, f"Envoi non annulé. {message}")
    return redirect('cession_detail', pk=cession.pk)
