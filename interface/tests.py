"""Socle de l'interface téléphone (lot 3.0) : accueil par rôle, menu, PWA publique sans donnée, coque présente."""
from datetime import date
from decimal import Decimal

from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from cessions.models import Cession, ProduitAgricole
from finance.models import Operation, ParametreFinancier
from interface.views_pwa import COQUE
from rapports.models import RapportJournalier
from users.models import User


def _user(tel, type_user, **autres):
    return User.objects.create_user(phone_number=tel, password='x', type_user=type_user, **autres)


class AccueilTests(TestCase):

    def test_la_connexion_mene_a_l_accueil(self):
        _user('70000001', 'finance')
        reponse = self.client.post(reverse('login'), {'phone_number': '70000001', 'password': 'x'})
        self.assertRedirects(reponse, reverse('accueil'))

    def test_accueil_financier_solde_avec_ajustement_et_envoi_en_echec(self):
        self.client.force_login(_user('70000001', 'finance', first_name='Mariam'))
        Operation.objects.create(operation_type='revenu', label='Vente', quantity=2, unit_price=500,
                                 operation_date=date(2026, 12, 1))
        Operation.objects.create(operation_type='depense', label='Essence', amount=Decimal('300'),
                                 is_manual_amount=True, operation_date=date(2026, 12, 1))
        ParametreFinancier.objects.create(solde_ajuster=Decimal('1000'))
        Cession.objects.create(produit=ProduitAgricole.objects.create(nom='Oignon'), quantite=100, prix_cession=350,
                               date_cession=date(2026, 12, 17), statut=Cession.STATUT_ECHEC,
                               derniere_erreur='DAMS Distribution est injoignable.')

        reponse = self.client.get(reverse('accueil'))

        self.assertEqual((reponse.context['entre'], reponse.context['sorti']), (Decimal('1000'), Decimal('300')))
        self.assertEqual(reponse.context['solde'], Decimal('1700'))
        self.assertContains(reponse, 'Bonjour, Mariam')
        self.assertContains(reponse, 'DAMS Distribution est injoignable.')
        libelles = [e['entree'].libelle for e in reponse.context['menu']['barre']]
        self.assertEqual(libelles, ['Accueil', 'Ventes', 'Dépenses', 'Envois'])

    def test_accueil_technique_rapport_du_jour(self):
        technicien = _user('70000002', 'superviseur')
        self.client.force_login(technicien)
        self.assertContains(self.client.get(reverse('accueil')), 'À faire')

        RapportJournalier.objects.create(superviseur=technicien, date=timezone.localdate(), activite_realisee='Irrigation')
        reponse = self.client.get(reverse('accueil'))
        self.assertContains(reponse, 'est écrit')
        libelles = [e['entree'].libelle for e in reponse.context['menu']['barre']]
        self.assertEqual(libelles, ['Accueil', 'Rapports', 'Agents'])

    def test_compte_sans_role_renvoye_vers_les_operations(self):
        self.client.force_login(_user('70000003', ''))
        self.assertRedirects(self.client.get(reverse('accueil')), reverse('operation_list'), fetch_redirect_response=False)

    def test_anonyme_renvoye_a_la_connexion(self):
        self.assertEqual(self.client.get(reverse('accueil')).status_code, 302)


class PWATests(TestCase):

    def test_manifeste_service_worker_et_hors_ligne_publics(self):
        manifeste = self.client.get(reverse('pwa_manifeste'))
        self.assertEqual(manifeste['Content-Type'], 'application/manifest+json')
        self.assertEqual(manifeste.json()['short_name'], 'DAMS Agro')

        sw = self.client.get(reverse('pwa_service_worker'))
        self.assertEqual(sw['Cache-Control'], 'no-cache')
        self.assertIn('agro-coque-', sw.content.decode())

        self.assertEqual(self.client.get(reverse('pwa_hors_ligne')).status_code, 200)

    def test_la_coque_est_construite_et_versionnee(self):
        manquants = [chemin for chemin in COQUE if not finders.find(chemin)]
        self.assertEqual(manquants, [], "Lancer `npm run build` dans theme/ et versionner le résultat.")
