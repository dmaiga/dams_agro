"""Cultures (hors périmètre, code et données gardés tant que `dams` les lit) : contrat de l'API en lecture."""
from datetime import date
from decimal import Decimal

from django.test import TestCase, override_settings

from cultures.models import BesoinCulture, Culture, FicheCulture, ParticipationCulture, RapportCulture
from users.models import Agent, User

CLE = {'HTTP_X_API_KEY': 'cle-test'}


@override_settings(DAMS_DISTRIBUTION_API_KEY='cle-test')
class CulturesAPITests(TestCase):

    def setUp(self):
        technicien = User.objects.create_user(phone_number='70000002', password='x', type_user='superviseur')
        self.fiche = FicheCulture.objects.create(technicien=technicien, date_debut=date(2026, 6, 1),
                                                 superficie_ha=Decimal('1.5'))
        mais = Culture.objects.get_or_create(nom='Maïs')[0]
        self.besoin = BesoinCulture.objects.create(fiche=self.fiche, culture=mais, rendement_estime=Decimal('4'),
                                                   rendement_reel=Decimal('5'), recolte_cloturee=True,
                                                   date_recolte=date(2026, 9, 1))
        rapport = RapportCulture.objects.create(besoin=self.besoin, bilan_activites='Bonne saison')
        agent = Agent.objects.create(superviseur=technicien, prenom='Sékou', nom='Diarra')
        ParticipationCulture.objects.create(rapport=rapport, agent=agent, implication=4, maitrise=3)

    def test_liste_et_detail(self):
        liste = self.client.get('/api/v1/cultures/', **CLE).json()
        self.assertEqual(liste['count'], 1)
        detail = self.client.get(f'/api/v1/cultures/{self.fiche.pk}/', **CLE)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()['id'], self.fiche.pk)

    def test_rapports_de_culture(self):
        reponse = self.client.get('/api/v1/cultures/rapports/', {'culture': 'maï'}, **CLE).json()
        self.assertEqual(reponse['count'], 1)

    def test_base_de_connaissances(self):
        (ligne,) = self.client.get('/api/v1/cultures/connaissances/', **CLE).json()
        self.assertEqual((ligne['culture'], ligne['nb_campagnes']), ('Maïs', 1))
        self.assertEqual(Decimal(str(ligne['ecart_pct'])), Decimal('25.0'))
        self.assertEqual(ligne['agents'][0]['prenom'], 'Sékou')
