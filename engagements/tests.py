"""Engagements superviseur ↔ champ (gardés tels quels, décision du 22/12/2026) : contrat de l'API lue et écrite par
`dams`, opérations générées, remboursements bornés au reste dû, clé exigée."""
from datetime import date
from decimal import Decimal

from django.test import TestCase, override_settings

from engagements.models import EngagementFinancier
from finance.models import Operation
from finance.services import depenses, totaux, ventes

CLE = {'HTTP_X_API_KEY': 'cle-test'}


@override_settings(DAMS_DISTRIBUTION_API_KEY='cle-test')
class EngagementsAPITests(TestCase):

    def _creer(self, nature='avance_tresorerie', montant='50000', **autres):
        donnees = {'nature': nature, 'montant_initial': montant, 'label': 'Pompe', 'reference_superviseur': 'SUP-1',
                   'date_engagement': '2026-12-10', **autres}
        return self.client.post('/api/v1/engagements/', donnees, content_type='application/json', **CLE)

    def test_cle_exigee_en_ecriture(self):
        reponse = self.client.post('/api/v1/engagements/', {}, content_type='application/json')
        self.assertEqual(reponse.status_code, 403)
        self.assertFalse(EngagementFinancier.objects.exists())

    def test_avance_cree_un_revenu_hors_des_ventes(self):
        reponse = self._creer()
        self.assertEqual(reponse.status_code, 201)
        engagement = EngagementFinancier.objects.get()
        operation = engagement.operation_generee
        self.assertEqual((operation.operation_type, operation.amount), ('revenu', Decimal('50000')))
        self.assertEqual(reponse.json()['etat'], 'ouvert')
        self.assertEqual(reponse.json()['reste_a_rembourser'], '50000.00')
        self.assertFalse(ventes().exists())
        self.assertEqual(totaux(Operation.objects.all())['revenus'], Decimal('50000'))

    def test_depense_pour_compte_ne_cree_pas_d_operation(self):
        self._creer(nature='depense_compte')
        self.assertIsNone(EngagementFinancier.objects.get().operation_generee)
        self.assertFalse(Operation.objects.exists())

    def test_remboursements_partiel_puis_total(self):
        self._creer()
        pk = EngagementFinancier.objects.get().pk
        url = f'/api/v1/engagements/{pk}/remboursements/'
        self.assertEqual(self.client.post(url, {'montant': '20000', 'date_remboursement': '2026-12-15'},
                                          content_type='application/json', **CLE).status_code, 201)
        detail = self.client.get(f'/api/v1/engagements/{pk}/', **CLE).json()
        self.assertEqual((detail['etat'], detail['reste_a_rembourser']), ('partiel', '30000.00'))
        self.client.post(url, {'montant': '30000'}, content_type='application/json', **CLE)
        engagement = EngagementFinancier.objects.get()
        self.assertEqual((engagement.etat, engagement.reste_a_rembourser), ('solde', Decimal('0')))
        # Chaque remboursement est une dépense générée, hors des dépenses saisies au champ.
        self.assertEqual(Operation.objects.filter(operation_type='depense').count(), 2)
        self.assertFalse(depenses().exists())

    def test_remboursement_au_dela_du_reste_refuse(self):
        self._creer(montant='10000')
        pk = EngagementFinancier.objects.get().pk
        reponse = self.client.post(f'/api/v1/engagements/{pk}/remboursements/', {'montant': '15000'},
                                   content_type='application/json', **CLE)
        self.assertEqual(reponse.status_code, 400)
        self.assertFalse(Operation.objects.filter(operation_type='depense').exists())

    def test_liste_filtree_et_tableau_de_bord(self):
        self._creer()
        self._creer(nature='depense_compte', montant='5000', reference_superviseur='SUP-2')
        liste = self.client.get('/api/v1/engagements/', {'reference_superviseur': 'SUP-2'}, **CLE).json()
        self.assertEqual([e['montant_initial'] for e in liste], ['5000.00'])
        tableau = self.client.get('/api/v1/engagements/dashboard/', **CLE).json()
        self.assertEqual((tableau['nombre_engagements'], Decimal(str(tableau['total_engage']))),
                         (2, Decimal('55000')))

    def test_opération_générée_non_modifiable_depuis_les_ecrans(self):
        self._creer()
        operation = EngagementFinancier.objects.get().operation_generee
        self.assertTrue(operation.est_generee)
        self.assertEqual(date(2026, 12, 10), operation.operation_date)


class EngagementsEcransTests(TestCase):
    """Écrans des engagements (ancien gabarit), ouverts depuis « Plus » : responsable financier seulement."""

    def test_ouverts_au_financier_fermes_au_technicien(self):
        from users.models import User
        self.client.force_login(User.objects.create_user(phone_number='70000001', password='x', type_user='finance'))
        self.assertEqual(self.client.get('/engagements/').status_code, 200)
        self.client.force_login(User.objects.create_user(phone_number='70000002', password='x',
                                                         type_user='superviseur'))
        self.assertEqual(self.client.get('/engagements/').status_code, 403)
