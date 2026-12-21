"""Accueil de l'interface téléphone, par rôle (maquettes de docs/design/maquette/, sans cultures ni stock)."""
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from cessions.models import Cession
from finance.models import Operation, ParametreFinancier
from finance.services import totaux
from rapports.models import RapportJournalier


def chiffres_financier():
    """Argent entré, sorti et solde du champ. Le solde inclut l'ajustement interne, sans le détailler : il n'est montré
    qu'au responsable financier, jamais à dams (décision du 21/12/2026)."""
    chiffres = totaux(Operation.objects.all())
    ajustement = ParametreFinancier.get_solo().solde_ajuster
    return {'entre': chiffres['revenus'], 'sorti': chiffres['depenses'], 'solde': chiffres['resultat'] + ajustement}


@login_required
def accueil(request):
    user = request.user
    if user.type_user == 'finance':
        return render(request, 'interface/accueil_financier.html', {
            **chiffres_financier(),
            'envois_en_echec': Cession.objects.filter(statut=Cession.STATUT_ECHEC).select_related('produit'),
        })
    if user.type_user == 'superviseur':
        aujourdhui = timezone.localdate()
        return render(request, 'interface/accueil_technique.html', {
            'aujourdhui': aujourdhui,
            'rapport_du_jour': RapportJournalier.objects.filter(superviseur=user, date=aujourdhui).first(),
        })
    return redirect('operation_list')
