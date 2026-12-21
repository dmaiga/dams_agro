"""Opérations du champ : une opération se corrige en la modifiant (historique), s'annule avec un motif, et les totaux
sont de simples sommes des opérations non annulées, identiques sur le web et dans l'API (décision du 21/12/2026)."""
from datetime import date
from decimal import Decimal

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from finance.models import Categorie, HistoriqueOperation, Operation, ParametreFinancier
from finance.services import totaux
from users.models import User


def _vente(**autres):
    valeurs = dict(operation_type='revenu', label='Vente de concombre', quantity=Decimal('5'),
                   unit_price=Decimal('19500'), operation_date=date(2026, 12, 7))
    valeurs.update(autres)
    return Operation.objects.create(**valeurs)


class _Base(TestCase):

    def setUp(self):
        self.finance = User.objects.create_user(phone_number='70000001', password='x', type_user='finance')
        self.client.force_login(self.finance)
        self.fonctionnement = Categorie.objects.create(nom='Fonctionnement', usage_type='depense')


class ModificationTests(_Base):

    def test_corriger_le_prix_garde_l_ancien_dans_l_historique(self):
        vente = _vente()

        reponse = self.client.post(reverse('operation_update', args=[vente.pk]), {
            'label': 'Vente de concombre', 'quantity': '5', 'unit_price': '1900', 'operation_date': '2026-12-07',
            'note': '', 'motif': 'erreur de prix',
        })

        self.assertRedirects(reponse, reverse('operation_detail', args=[vente.pk]))
        vente.refresh_from_db()
        self.assertEqual(vente.amount, Decimal('9500'))
        ligne = vente.historique.get()
        self.assertEqual(ligne.action, HistoriqueOperation.MODIFICATION)
        self.assertEqual(ligne.avant, {'prix unitaire': '19500.00', 'montant': '97500.00'})
        self.assertEqual(ligne.apres, {'prix unitaire': '1900.00', 'montant': '9500.00'})
        self.assertEqual(ligne.motif, 'erreur de prix')
        self.assertEqual(ligne.utilisateur, self.finance)
        self.assertEqual(Operation.objects.count(), 1)

    def test_rien_ne_change_pas_d_historique(self):
        vente = _vente()
        self.client.post(reverse('operation_update', args=[vente.pk]), {
            'label': 'Vente de concombre', 'quantity': '5', 'unit_price': '19500', 'operation_date': '2026-12-07',
            'note': ''})
        self.assertFalse(vente.historique.exists())

    def test_depense_par_son_seul_montant(self):
        self.client.post(reverse('expense_create'), {
            'categorie': self.fonctionnement.pk, 'label': 'Essence', 'amount': '2500', 'operation_date': '2026-12-20'})

        essence = Operation.objects.get()
        self.assertEqual(essence.operation_type, 'depense')
        self.assertEqual(essence.amount, Decimal('2500'))
        self.assertTrue(essence.is_manual_amount)
        self.assertIsNone(essence.quantity)

    def test_depense_avec_quantite_et_prix_calcule_le_montant(self):
        self.client.post(reverse('expense_create'), {
            'categorie': self.fonctionnement.pk, 'label': 'Sacs', 'quantity': '4', 'unit_price': '500',
            'amount': '999', 'operation_date': '2026-12-20'})
        self.assertEqual(Operation.objects.get().amount, Decimal('2000'))

    def test_depense_sans_montant_refusee(self):
        self.client.post(reverse('expense_create'), {
            'categorie': self.fonctionnement.pk, 'label': 'Essence', 'quantity': '2', 'operation_date': '2026-12-20'})
        self.assertFalse(Operation.objects.exists())


class AnnulationTests(_Base):

    def test_annuler_avec_motif(self):
        vente = _vente()

        self.client.post(reverse('operation_annuler', args=[vente.pk]), {'motif': 'saisie en double'})

        vente.refresh_from_db()
        self.assertTrue(vente.est_annulee)
        self.assertEqual(vente.motif_annulation, 'saisie en double')
        self.assertEqual(vente.historique.get().action, HistoriqueOperation.ANNULATION)
        self.assertEqual(totaux(Operation.objects.all())['revenus'], 0)

    def test_annuler_sans_motif_refuse(self):
        vente = _vente()
        self.client.post(reverse('operation_annuler', args=[vente.pk]), {'motif': '  '})
        vente.refresh_from_db()
        self.assertFalse(vente.est_annulee)

    def test_une_operation_annulee_ne_se_modifie_plus(self):
        vente = _vente(est_annulee=True)
        reponse = self.client.post(reverse('operation_update', args=[vente.pk]), {
            'label': 'x', 'quantity': '1', 'unit_price': '1', 'operation_date': '2026-12-07'})
        self.assertRedirects(reponse, reverse('operation_detail', args=[vente.pk]))
        vente.refresh_from_db()
        self.assertEqual(vente.label, 'Vente de concombre')


class TotauxEtAPITests(_Base):

    def setUp(self):
        super().setUp()
        _vente(quantity=Decimal('5'), unit_price=Decimal('1900'))                      # 9 500
        _vente(quantity=Decimal('1'), unit_price=Decimal('500'), est_annulee=True)      # ne compte pas
        Operation.objects.create(operation_type='depense', label='Essence', amount=Decimal('2000'),
                                 is_manual_amount=True, operation_date=date(2026, 12, 8), categorie=self.fonctionnement)
        ParametreFinancier.objects.create(solde_ajuster=Decimal('252450'))

    def test_web_et_api_donnent_les_memes_totaux_sans_ajustement(self):
        web = self.client.get(reverse('operation_list')).context
        api = self.client.get('/api/dashboard/').json()

        self.assertEqual((web['revenus'], web['depenses']), (Decimal('9500'), Decimal('2000')))
        self.assertEqual((Decimal(str(api['revenus'])), Decimal(str(api['depenses']))), (Decimal('9500'), Decimal('2000')))
        self.assertEqual(Decimal(str(api['solde'])), Decimal('7500'))
        self.assertNotIn('ajustement_solde', api)
        self.assertEqual(api['nombre_operations'], 2)

    def test_contrat_operations_pour_dams(self):
        vente = Operation.objects.filter(operation_type='revenu', est_annulee=False).get()
        HistoriqueOperation.objects.create(operation=vente, action='modification', avant={'montant': '1'},
                                           apres={'montant': '9500'}, date_action=vente.created_at)

        liste = self.client.get('/api/operations/').json()
        detail = self.client.get(f'/api/operations/{vente.pk}/').json()

        ligne = next(o for o in liste if o['id'] == vente.pk)
        self.assertEqual((ligne['montant'], ligne['est_modifiee'], ligne['est_annulee']), ('9500.00', True, False))
        self.assertEqual(detail['historique'][0]['apres'], {'montant': '9500'})
        self.assertNotIn('corrections', detail)


class AccesTests(_Base):

    def test_superviseur_refuse_partout_dans_la_finance(self):
        vente = _vente()
        superviseur = User.objects.create_user(phone_number='70000002', password='x', type_user='superviseur')
        self.client.force_login(superviseur)

        for url in (reverse('operation_list'), reverse('operation_detail', args=[vente.pk]),
                    reverse('operation_update', args=[vente.pk]), reverse('expense_create'),
                    reverse('product_list'), reverse('category_list')):
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.assertEqual(self.client.post(reverse('operation_annuler', args=[vente.pk]), {'motif': 'x'}).status_code, 403)

    def test_anonyme_redirige(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('operation_list')).status_code, 302)


class MigrationCorrectionsTests(TransactionTestCase):
    """Migration 0012 : chaque ancienne correction est reportée dans son opération d'origine (historique compris),
    les transports saisis en revenus deviennent des dépenses."""

    avant = [('finance', '0011_historique_et_annulation')]
    apres = [('finance', '0013_retirer_corrects_operation')]

    def tearDown(self):
        MigrationExecutor(connection).migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())

    def test_report_des_corrections_et_des_transports(self):
        executeur = MigrationExecutor(connection)
        executeur.migrate(self.avant)
        anciennes = executeur.loader.project_state(self.avant).apps
        Operation_ = anciennes.get_model('finance', 'Operation')
        Categorie_ = anciennes.get_model('finance', 'Categorie')
        Categorie_.objects.create(nom='Fonctionnement', usage_type='depense')

        def creer(**valeurs):
            valeurs.setdefault('operation_date', date(2026, 7, 6))
            valeurs.setdefault('operation_type', 'revenu')
            return Operation_.objects.create(**valeurs)

        glace = creer(label='Vente de glace', quantity=15, unit_price=1000, amount=15000)
        creer(label='Correction - Vente de glace', amount=1500, is_manual_amount=True, corrects_operation=glace)
        mais = creer(label='Vente de maïs', quantity=127, unit_price=195, amount=24765)
        creer(label='Correction - Vente de maïs', amount=21000, is_manual_amount=True, corrects_operation=mais,
              note='3 à 200')
        transport = creer(id=96, label='Transport des sacs de concombre pour bko', quantity=1, unit_price=4000,
                          amount=4000)

        executeur = MigrationExecutor(connection)
        executeur.loader.build_graph()
        executeur.migrate(self.apres)
        nouvelles = executeur.loader.project_state(self.apres).apps
        Operation_ = nouvelles.get_model('finance', 'Operation')
        Historique_ = nouvelles.get_model('finance', 'HistoriqueOperation')

        self.assertEqual(Operation_.objects.count(), 3)
        glace = Operation_.objects.get(pk=glace.pk)
        self.assertEqual((glace.amount, glace.unit_price, glace.is_manual_amount), (1500, 100, False))
        mais = Operation_.objects.get(pk=mais.pk)
        self.assertEqual((mais.amount, mais.quantity, mais.unit_price, mais.is_manual_amount), (21000, 127, None, True))
        self.assertIn('3 à 200', Historique_.objects.get(operation_id=mais.pk).motif)
        transport = Operation_.objects.get(pk=transport.pk)
        self.assertEqual((transport.operation_type, transport.categorie.nom), ('depense', 'Fonctionnement'))
        self.assertEqual(Historique_.objects.count(), 3)
