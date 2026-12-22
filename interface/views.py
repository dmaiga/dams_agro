"""Interface téléphone : accueil par rôle, historique du responsable financier, mot de passe (maquettes de
docs/design/maquette/, sans cultures ni stock)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.shortcuts import render
from django.urls import reverse_lazy
from django.utils import timezone

from cessions.models import Cession
from finance.models import Operation, ParametreFinancier
from finance.services import totaux
from finance.views import finance_requise
from interface.services.historique import GENRES, evenements
from interface.services.liste import paginer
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
    # Compte sans rôle : aucune page ne lui est ouverte ; il le voit clairement au lieu d'un refus.
    return render(request, 'interface/sans_role.html')


@finance_requise
def historique(request):
    """Historique du responsable financier : ventes, dépenses, corrections, annulations, envois."""
    genre = request.GET.get('genre', GENRES[0][0])
    if genre not in dict(GENRES):
        genre = GENRES[0][0]
    recherche = request.GET.get('q', '').strip()
    page, parametres = paginer(request, evenements(genre, recherche))
    return render(request, 'interface/historique.html', {
        'page': page, 'parametres': parametres, 'genre': genre, 'genres': GENRES, 'recherche': recherche,
    })


class MotDePasseView(PasswordChangeView):
    """Changer son mot de passe (menu « Plus », section Compte), pour tout compte connecté."""
    template_name = 'interface/mot_de_passe.html'
    success_url = reverse_lazy('accueil')

    def form_valid(self, form):
        messages.success(self.request, "Mot de passe changé.")
        return super().form_valid(form)
