from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_POST

from cessions.forms import CessionForm
from cessions.models import Cession
from cessions.services import annuler_cession, transmettre_cession


def _verifier_acces(request):
    # Déclaration des cessions réservée au responsable financier — un
    # technicien de terrain (superviseur) n'a pas à déclarer ce qui est
    # cédé à DAMS Distribution. Même branche que engagements/finance.
    if request.user.est_superviseur:
        raise PermissionDenied


def _message_transmission(request, cession, reussi, succes):
    if reussi:
        messages.success(request, succes)
    else:
        messages.warning(
            request,
            f"Envoi enregistré, mais non transmis à DAMS Distribution : "
            f"{cession.derniere_erreur} Utilisez « Renvoyer » dans la liste."
        )


@login_required
def cession_list(request):

    _verifier_acces(request)

    cessions = Cession.objects.select_related('produit')

    context = {
        'cessions': cessions,
    }

    return render(
        request,
        'cessions/list.html',
        context
    )


@login_required
def cession_create(request):

    _verifier_acces(request)

    if request.method == 'POST':

        form = CessionForm(request.POST)

        if form.is_valid():

            cession = form.save()

            # La cession est déjà acquise localement à ce stade — la
            # transmission est une étape supplémentaire dont l'échec ne
            # doit jamais remettre en cause l'enregistrement local.
            _message_transmission(
                request, cession, transmettre_cession(cession),
                "Envoi enregistré et transmis à DAMS Distribution."
            )

            return redirect('cession_list')

    else:

        # « Refaire » un envoi annulé : le formulaire reprend ses valeurs.
        initial = {}
        depuis = Cession.objects.filter(pk=request.GET.get('depuis') or 0).first() \
            if (request.GET.get('depuis') or '').isdigit() else None
        if depuis is not None:
            initial = {
                'produit': depuis.produit_id,
                'quantite': depuis.quantite,
                'prix_cession': depuis.prix_cession,
                'date_cession': depuis.date_cession,
            }

        form = CessionForm(initial=initial)

    context = {
        'form': form,
    }

    return render(
        request,
        'cessions/form.html',
        context
    )


@login_required
@require_POST
def cession_renvoyer(request, pk):

    _verifier_acces(request)

    cession = get_object_or_404(Cession, pk=pk)

    if not cession.peut_etre_renvoyee:
        messages.info(request, "Cet envoi n'est pas à renvoyer.")
        return redirect('cession_list')

    _message_transmission(
        request, cession, transmettre_cession(cession),
        "Envoi transmis à DAMS Distribution."
    )

    return redirect('cession_list')


@login_required
@require_POST
def cession_annuler(request, pk):

    _verifier_acces(request)

    cession = get_object_or_404(Cession, pk=pk)

    annulee, message = annuler_cession(cession)

    if annulee:
        messages.success(request, message)
    else:
        messages.error(request, f"Envoi non annulé. {message}")

    return redirect('cession_list')
