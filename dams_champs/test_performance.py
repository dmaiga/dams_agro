"""Garde-fou de performance : aucune page ni aucun endpoint ne fait de requête par ligne (N+1).

Chaque page et chaque adresse de l'API est mesurée avec 2 lignes de chaque sorte, puis avec 12 : le nombre de requêtes
ne doit pas augmenter. Une nouvelle page ou adresse s'ajoute aux listes ci-dessous."""
from datetime import date, timedelta
from decimal import Decimal

from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from cessions.models import Cession, ProduitAgricole
from engagements.services import creer_engagement, enregistrer_remboursement
from finance.models import Categorie, HistoriqueOperation, Operation
from rapports.models import ParticipationAgent, RapportJournalier
from users.models import Agent, User

PAGES_FINANCE = ['/accueil/', '/finance/ventes/', '/finance/depenses/', '/cessions/', '/historique/',
                 '/finance/categories/', '/finance/ventes/nouvelle/', '/finance/depenses/nouvelle/', '/cessions/creer/',
                 '/engagements/']
PAGES_TECHNIQUE = ['/accueil/', '/users/agents/', '/rapports/', '/rapports/nouveau/']
API = ['/api/v1/dashboard/', '/api/v1/operations/', '/api/v1/categories/', '/api/v1/rapports/',
       '/api/v1/superviseurs/', '/api/v1/cessions/', '/api/v1/cessions/dashboard/', '/api/v1/engagements/',
       '/api/v1/engagements/dashboard/', '/api/v1/cultures/', '/api/v1/cultures/connaissances/']


def peupler(n):
    finance = User.objects.get_or_create(phone_number='70000001', defaults={'type_user': 'finance'})[0]
    tech = User.objects.get_or_create(phone_number='70000002', defaults={'type_user': 'superviseur'})[0]
    cat = Categorie.objects.get_or_create(nom='Fonctionnement', defaults={'usage_type': 'depense'})[0]
    for i in range(n):
        p = ProduitAgricole.objects.create(nom=f'produit {i} {n}')
        v = Operation.objects.create(operation_type='revenu', label='V', quantity=1, unit_price=100,
                                     operation_date=date(2026, 12, 1), produit_vendu=p)
        HistoriqueOperation.objects.create(operation=v, action='modification', avant={'montant': '1'},
                                           apres={'montant': '2'}, date_action=timezone.now(), utilisateur=finance)
        Operation.objects.create(operation_type='depense', label='D', amount=Decimal('10'), is_manual_amount=True,
                                 operation_date=date(2026, 12, 1), categorie=cat)
        Cession.objects.create(produit=p, quantite=1, prix_cession=1, date_cession=date(2026, 12, 1))
        a = Agent.objects.create(superviseur=tech, prenom=f'A{i}', nom='N')
        r = RapportJournalier.objects.create(superviseur=tech, date=date(2026, 12, 1) - timedelta(days=i),
                                             activite_realisee='x')
        ParticipationAgent.objects.create(rapport=r, agent=a)
        e = creer_engagement(nature='avance_tresorerie', montant_initial=Decimal('100'), label='e',
                             reference_superviseur='S')
        enregistrer_remboursement(engagement=e, montant=Decimal('10'))
    return finance, tech


@override_settings(DAMS_DISTRIBUTION_API_KEY='cle')
class PasDeRequeteParLigneTests(TestCase):

    def mesurer(self, n):
        finance, tech = peupler(n)
        resultats = {}
        for compte, urls in ((finance, PAGES_FINANCE), (tech, PAGES_TECHNIQUE)):
            self.client.force_login(compte)
            for url in urls:
                with CaptureQueriesContext(connection) as q:
                    self.client.get(url)
                resultats[f'{compte.type_user} {url}'] = len(q)
        self.client.logout()
        for url in API:
            with CaptureQueriesContext(connection) as q:
                self.client.get(url, HTTP_X_API_KEY='cle')
            resultats[f'api {url}'] = len(q)
        vente = Operation.objects.filter(operation_type='revenu').first()
        self.client.force_login(finance)
        depense = Operation.objects.filter(operation_type='depense').first()
        rapport = RapportJournalier.objects.first()
        engagement = Operation.objects.filter(engagement_origine__isnull=False).first().engagement_origine.first()
        pages = {'vente detail': f'/finance/ventes/{vente.pk}/', 'vente corriger': f'/finance/ventes/{vente.pk}/corriger/',
                 'depense detail': f'/finance/depenses/{depense.pk}/', 'engagement detail': f'/engagements/{engagement.pk}/',
                 'api operation': f'/api/v1/operations/{vente.pk}/', 'api engagement': f'/api/v1/engagements/{engagement.pk}/'}
        for nom, url in pages.items():
            if url.startswith('/api/'):
                self.client.logout()
            with CaptureQueriesContext(connection) as q:
                self.client.get(url, HTTP_X_API_KEY='cle')
            resultats[nom] = len(q)
        self.client.force_login(tech)
        with CaptureQueriesContext(connection) as q:
            self.client.get(f'/rapports/{rapport.pk}/')
        resultats['rapport detail'] = len(q)
        return resultats

    def test_le_nombre_de_requetes_ne_depend_pas_du_volume(self):
        petit = self.mesurer(2)
        grand = self.mesurer(10)  # s'ajoute aux 2 premières : 12 lignes de chaque sorte
        croissants = {cle: (petit[cle], grand[cle]) for cle in petit if grand[cle] > petit[cle]}
        self.assertEqual(croissants, {}, "Requêtes qui augmentent avec le nombre de lignes (avant, après).")
