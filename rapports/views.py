"""Rapports du responsable technique (interface téléphone) : liste, rapport du jour en étapes, détail."""
from datetime import date, timedelta

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from interface.services.liste import paginer
from rapports.forms import RapportJournalierForm, presences_formset
from rapports.models import RapportJournalier
from rapports.services import agents_proposes, creer_rapport, mois_des_rapports, rapports_du_superviseur
from users.acces import technique_requise


def _mois_demande(valeur):
    """`?mois=2026-12` en date du premier du mois ; une valeur invalide est ignorée."""
    try:
        annee, mois = valeur.split('-')
        return date(int(annee), int(mois), 1)
    except (AttributeError, ValueError):
        return None


@technique_requise
def rapport_list(request):
    recherche = request.GET.get('q', '').strip()
    mois = _mois_demande(request.GET.get('mois'))
    page, parametres = paginer(request, rapports_du_superviseur(request.user, recherche, mois))
    return render(request, 'rapports/rapport_list.html', {
        'page': page,
        'parametres': parametres,
        'recherche': recherche,
        'mois': mois,
        'mois_possibles': mois_des_rapports(request.user),
        'a_des_rapports': request.user.rapports.exists(),
    })


@technique_requise
def rapport_create(request):
    agents = agents_proposes(request.user)
    donnees = request.POST if request.method == 'POST' else None
    form = RapportJournalierForm(donnees, initial={'date': timezone.localdate()})
    presences = presences_formset(agents, donnees)
    if donnees is not None and form.is_valid() and presences.is_valid():
        rapport = creer_rapport(request.user, form.cleaned_data, presences.presences())
        messages.success(request, f"Le rapport du {rapport.date:%d/%m/%Y} est enregistré.")
        return redirect('rapport_detail', pk=rapport.pk)
    aujourdhui = timezone.localdate()
    return render(request, 'rapports/rapport_create.html', {
        'form': form,
        'presences': presences,
        'aujourdhui': aujourdhui,
        'hier': aujourdhui - timedelta(days=1),
    })


@technique_requise
def rapport_detail(request, pk):
    # Un rapport d'un autre superviseur donne 404 (pas de fuite par l'URL).
    rapport = get_object_or_404(RapportJournalier, pk=pk, superviseur=request.user)
    return render(request, 'rapports/rapport_detail.html', {
        'rapport': rapport,
        'participants': rapport.participants.select_related('agent').order_by('agent__nom', 'agent__prenom'),
    })
