"""Opérations du champ : une opération se corrige en la modifiant (historique), s'annule avec un motif, et les totaux
sont de simples sommes des opérations non annulées, identiques sur le web et dans l'API (décision du 21/12/2026)."""
from datetime import date
from decimal import Decimal

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from cessions.models import ProduitAgricole
from engagements.models import EngagementFinancier
from finance.models import Categorie, HistoriqueOperation, Operation, ParametreFinancier
from finance.services import MOTIF_REPRISE, totaux
from users.models import User


def _produit(nom='Concombre'):
    return ProduitAgricole.objects.get_or_create(nom=ProduitAgricole.normaliser_nom(nom))[0]


def _vente(**autres):
    valeurs = dict(operation_type='revenu', label='Vente de concombre', quantity=Decimal('5'),
                   unit_price=Decimal('19500'), operation_date=date(2026, 12, 7), produit_vendu=_produit())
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

        reponse = self.client.post(reverse('vente_update', args=[vente.pk]), {
            'produit_vendu': vente.produit_vendu_id, 'quantity': '5', 'unit_price': '1900',
            'operation_date': '2026-12-07', 'note': '', 'motif': 'erreur de prix',
        })

        self.assertRedirects(reponse, reverse('vente_detail', args=[vente.pk]))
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
        self.client.post(reverse('vente_update', args=[vente.pk]), {
            'produit_vendu': vente.produit_vendu_id, 'quantity': '5', 'unit_price': '19500',
            'operation_date': '2026-12-07', 'note': '', 'motif': 'vérification'})
        self.assertFalse(vente.historique.exists())

    def test_depense_par_son_seul_montant(self):
        self.client.post(reverse('depense_create'), {
            'categorie': self.fonctionnement.pk, 'label': 'Essence', 'amount': '2500', 'operation_date': '2026-12-20'})

        essence = Operation.objects.get()
        self.assertEqual(essence.operation_type, 'depense')
        self.assertEqual(essence.amount, Decimal('2500'))
        self.assertTrue(essence.is_manual_amount)
        self.assertIsNone(essence.quantity)

    def test_depense_avec_quantite_et_prix_calcule_le_montant(self):
        self.client.post(reverse('depense_create'), {
            'categorie': self.fonctionnement.pk, 'label': 'Sacs', 'quantity': '4', 'unit_price': '500',
            'amount': '999', 'operation_date': '2026-12-20'})
        self.assertEqual(Operation.objects.get().amount, Decimal('2000'))

    def test_depense_sans_montant_refusee(self):
        self.client.post(reverse('depense_create'), {
            'categorie': self.fonctionnement.pk, 'label': 'Essence', 'quantity': '2', 'operation_date': '2026-12-20'})
        self.assertFalse(Operation.objects.exists())


class AnnulationTests(_Base):

    def test_annuler_avec_motif(self):
        vente = _vente()

        self.client.post(reverse('vente_annuler', args=[vente.pk]), {'motif': 'saisie en double'})

        vente.refresh_from_db()
        self.assertTrue(vente.est_annulee)
        self.assertEqual(vente.motif_annulation, 'saisie en double')
        self.assertEqual(vente.historique.get().action, HistoriqueOperation.ANNULATION)
        self.assertEqual(totaux(Operation.objects.all())['revenus'], 0)

    def test_annuler_sans_motif_refuse(self):
        vente = _vente()
        self.client.post(reverse('vente_annuler', args=[vente.pk]), {'motif': '  '})
        vente.refresh_from_db()
        self.assertFalse(vente.est_annulee)

    def test_une_operation_annulee_ne_se_modifie_plus(self):
        vente = _vente(est_annulee=True)
        reponse = self.client.post(reverse('vente_update', args=[vente.pk]), {
            'produit_vendu': vente.produit_vendu_id, 'quantity': '1', 'unit_price': '1',
            'operation_date': '2026-12-07'})
        self.assertRedirects(reponse, reverse('vente_detail', args=[vente.pk]))
        vente.refresh_from_db()
        self.assertEqual(vente.label, 'Vente de concombre')


@override_settings(DAMS_DISTRIBUTION_API_KEY='cle-test')
class TotauxEtAPITests(_Base):

    def setUp(self):
        super().setUp()
        self.client.defaults['HTTP_X_API_KEY'] = 'cle-test'
        _vente(quantity=Decimal('5'), unit_price=Decimal('1900'))                      # 9 500
        _vente(quantity=Decimal('1'), unit_price=Decimal('500'), est_annulee=True)      # ne compte pas
        Operation.objects.create(operation_type='depense', label='Essence', amount=Decimal('2000'),
                                 is_manual_amount=True, operation_date=date(2026, 12, 8), categorie=self.fonctionnement)
        ParametreFinancier.objects.create(solde_ajuster=Decimal('252450'))

    def test_web_et_api_donnent_les_memes_totaux_sans_ajustement(self):
        web = self.client.get(reverse('accueil')).context
        api = self.client.get('/api/v1/dashboard/').json()

        self.assertEqual((web['entre'], web['sorti']), (Decimal('9500'), Decimal('2000')))
        self.assertEqual((Decimal(str(api['revenus'])), Decimal(str(api['depenses']))), (Decimal('9500'), Decimal('2000')))
        self.assertEqual(Decimal(str(api['solde'])), Decimal('7500'))
        self.assertNotIn('ajustement_solde', api)
        self.assertEqual(api['nombre_operations'], 2)
        self.assertNotIn('nombre_produits', api)
        self.assertNotIn('nombre_agents', api)

    def test_plus_de_produits_suivis_ni_de_repartition(self):
        self.assertEqual(self.client.get('/api/v1/produits/').status_code, 404)
        self.assertEqual(self.client.get('/api/v1/agents/').status_code, 404)

    def test_ancienne_liste_des_operations_mene_a_l_historique(self):
        self.assertRedirects(self.client.get(reverse('operation_list')), reverse('historique'))

    def test_contrat_operations_pour_dams(self):
        vente = Operation.objects.filter(operation_type='revenu', est_annulee=False).get()
        HistoriqueOperation.objects.create(operation=vente, action='modification', avant={'montant': '1'},
                                           apres={'montant': '9500'}, date_action=vente.created_at)

        liste = self.client.get('/api/v1/operations/').json()
        detail = self.client.get(f'/api/v1/operations/{vente.pk}/').json()

        ligne = next(o for o in liste if o['id'] == vente.pk)
        self.assertEqual((ligne['montant'], ligne['est_modifiee'], ligne['est_annulee']), ('9500.00', True, False))
        self.assertEqual(ligne['montant_initial'], '1')       # l'ancien montant, sans lire le détail
        self.assertEqual(detail['historique'][0]['apres'], {'montant': '9500'})
        self.assertNotIn('corrections', detail)


class AccesTests(_Base):

    def test_superviseur_refuse_partout_dans_la_finance(self):
        vente = _vente()
        superviseur = User.objects.create_user(phone_number='70000002', password='x', type_user='superviseur')
        self.client.force_login(superviseur)

        for url in (reverse('operation_list'), reverse('depense_create'), reverse('category_list'),
                    reverse('vente_list'),
                    reverse('vente_create'), reverse('vente_detail', args=[vente.pk]),
                    reverse('vente_update', args=[vente.pk]), reverse('depense_list'),
                    reverse('depense_detail', args=[vente.pk]), reverse('historique')):
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.assertEqual(self.client.post(reverse('vente_annuler', args=[vente.pk]), {'motif': 'x'}).status_code, 403)

    def test_anonyme_redirige(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('operation_list')).status_code, 302)


class VenteTests(_Base):
    """Vente sur un écran : produit de la liste unique ou nouveau produit, quantité, prix, date, commentaire."""

    def _poster(self, **valeurs):
        donnees = {'quantity': '30', 'unit_price': '350', 'operation_date': '2026-12-18', 'note': ''}
        donnees.update(valeurs)
        return self.client.post(reverse('vente_create'), donnees)

    def test_vente_d_un_produit_de_la_liste(self):
        oignon = _produit('Oignon')
        reponse = self._poster(produit_vendu=oignon.pk, note='Client du marché')
        self.assertRedirects(reponse, reverse('vente_list'))
        vente = Operation.objects.get()
        self.assertEqual((vente.operation_type, vente.produit_vendu, vente.amount), ('revenu', oignon, Decimal('10500')))
        self.assertEqual((vente.label, vente.note, vente.is_manual_amount), ('Vente : Oignon', 'Client du marché', False))
        self.assertIsNone(vente.categorie)

    def test_nouveau_produit_ajoute_a_la_liste_unique(self):
        self._poster(creer_produit='on', nouveau_produit='  piment  ')
        self.assertEqual(Operation.objects.get().produit_vendu, ProduitAgricole.objects.get(nom='piment'))

    def test_nouveau_produit_deja_connu_n_est_pas_cree_deux_fois(self):
        concombre = _produit('Concombre')
        self._poster(creer_produit='on', nouveau_produit='CONCOMBRE')
        self.assertEqual(ProduitAgricole.objects.count(), 1)
        self.assertEqual(Operation.objects.get().produit_vendu, concombre)

    def test_produit_obligatoire(self):
        self.assertContains(self._poster(), "Choisissez un produit dans la liste.")
        self.assertContains(self._poster(creer_produit='on'), "Tapez le nom du nouveau produit.")
        self.assertFalse(Operation.objects.exists())

    def test_correction_sans_motif_refusee(self):
        vente = _vente()
        reponse = self.client.post(reverse('vente_update', args=[vente.pk]), {
            'produit_vendu': vente.produit_vendu_id, 'quantity': '5', 'unit_price': '1900',
            'operation_date': '2026-12-07'})
        self.assertContains(reponse, 'Indiquez pourquoi vous corrigez.')
        vente.refresh_from_db()
        self.assertEqual(vente.unit_price, Decimal('19500'))

    def test_quantite_et_prix_obligatoires_et_positifs(self):
        produit = _produit()
        self.assertContains(self._poster(produit_vendu=produit.pk, quantity=''), 'La quantité est obligatoire.')
        self.assertContains(self._poster(produit_vendu=produit.pk, unit_price='0'),
                            'Le prix unitaire doit être supérieur à zéro.')
        self.assertFalse(Operation.objects.exists())

    def test_correction_du_produit_tracee_et_libelle_mis_a_jour(self):
        vente = _vente()
        tomate = _produit('Tomate')
        self.client.post(reverse('vente_update', args=[vente.pk]), {
            'produit_vendu': tomate.pk, 'quantity': '5', 'unit_price': '19500', 'operation_date': '2026-12-07',
            'motif': 'mauvais produit'})
        vente.refresh_from_db()
        self.assertEqual((vente.produit_vendu, vente.label), (tomate, 'Vente : Tomate'))
        ligne = vente.historique.get()
        self.assertEqual((ligne.avant['produit'], ligne.apres['produit']), ('Concombre', 'Tomate'))

    def test_vente_au_prix_inconnu_garde_son_montant(self):
        mais = _vente(label='Vente de maïs', quantity=Decimal('127'), unit_price=None, amount=Decimal('21000'),
                      is_manual_amount=True, produit_vendu=_produit('Maïs'))
        self.client.post(reverse('vente_update', args=[mais.pk]), {
            'produit_vendu': mais.produit_vendu_id, 'quantity': '127', 'unit_price': '',
            'operation_date': '2026-12-07', 'note': 'Payé en deux fois', 'motif': 'précision'})
        mais.refresh_from_db()
        self.assertEqual((mais.amount, mais.unit_price, mais.note), (Decimal('21000'), None, 'Payé en deux fois'))
        self.assertEqual(mais.label, 'Vente de maïs')


class DepenseTests(_Base):
    """Dépense sur un écran : catégorie de la production, libellé, montant (quantité et prix facultatifs)."""

    def setUp(self):
        super().setUp()
        self.materiel = Categorie.objects.create(nom='Matériel', usage_type='depense')

    def _depense(self, **autres):
        valeurs = dict(operation_type='depense', label='Essence', amount=Decimal('2000'), is_manual_amount=True,
                       operation_date=date(2026, 12, 8), categorie=self.fonctionnement)
        valeurs.update(autres)
        return Operation.objects.create(**valeurs)

    def test_categories_proposees_seulement_celles_des_depenses(self):
        Categorie.objects.create(nom='Revenus', usage_type='revenu')
        form = self.client.get(reverse('depense_create')).context['form']
        self.assertEqual(list(form.fields['categorie'].queryset), [self.fonctionnement, self.materiel])

    def test_liste_filtres_et_total(self):
        essence = self._depense()
        pompe = self._depense(label='Pompe', amount=Decimal('50000'), categorie=self.materiel,
                              operation_date=date(2026, 11, 3))
        self._depense(label='Doublon', est_annulee=True)
        _vente()
        reponse = self.client.get(reverse('depense_list'))
        self.assertEqual(reponse.context['page'].paginator.count, 3)
        self.assertEqual(reponse.context['total'], Decimal('52000'))
        reponse = self.client.get(reverse('depense_list'), {'categorie': self.materiel.pk})
        self.assertEqual(list(reponse.context['page']), [pompe])
        reponse = self.client.get(reverse('depense_list'), {'mois': '2026-12', 'q': 'essence'})
        self.assertEqual(list(reponse.context['page']), [essence])

    def test_correction_tracee_et_annulation(self):
        depense = self._depense()
        reponse = self.client.post(reverse('depense_update', args=[depense.pk]), {
            'categorie': self.materiel.pk, 'label': 'Essence', 'amount': '2500', 'operation_date': '2026-12-08',
            'motif': 'reçu retrouvé'})
        self.assertRedirects(reponse, reverse('depense_detail', args=[depense.pk]))
        depense.refresh_from_db()
        self.assertEqual((depense.amount, depense.categorie), (Decimal('2500'), self.materiel))
        self.assertEqual(depense.historique.get().apres, {'catégorie': 'Matériel', 'montant': '2500.00'})
        self.client.post(reverse('depense_annuler', args=[depense.pk]), {'motif': 'en double'})
        depense.refresh_from_db()
        self.assertTrue(depense.est_annulee)
        self.assertContains(self.client.get(reverse('depense_detail', args=[depense.pk])), 'en double')

    def test_une_vente_n_est_pas_une_depense(self):
        vente = _vente()
        self.assertEqual(self.client.get(reverse('depense_detail', args=[vente.pk])).status_code, 404)


class CategoriesTests(_Base):

    def test_ajout_d_une_categorie_de_depense(self):
        reponse = self.client.post(reverse('category_list'), {'nom': '  semences '})
        self.assertRedirects(reponse, reverse('category_list'))
        semences = Categorie.objects.get(nom='Semences')
        self.assertEqual(semences.usage_type, 'depense')
        form = self.client.get(reverse('depense_create')).context['form']
        self.assertIn(semences, form.fields['categorie'].queryset)

    def test_nom_deja_pris_refuse(self):
        reponse = self.client.post(reverse('category_list'), {'nom': 'FONCTIONNEMENT'})
        self.assertContains(reponse, 'Cette catégorie existe déjà.')
        self.assertEqual(Categorie.objects.count(), 1)


class ListeDesVentesTests(_Base):

    def test_historique_lisible_sans_les_valeurs_inchangees(self):
        ligne = HistoriqueOperation(avant={'montant': '24765.00', 'type': 'revenu', 'prix unitaire': '195.00'},
                                    apres={'montant': '21000.00', 'type': 'revenu', 'prix unitaire': None})
        self.assertEqual(ligne.changements, [('montant', '24\u202f765', '21\u202f000'), ('prix unitaire', '195', '—')])
        transport = HistoriqueOperation(avant={'type': 'revenu'}, apres={'type': 'depense'})
        self.assertEqual(transport.changements, [('type', 'revenu', 'dépense')])

    def test_liste_vide(self):
        self.assertContains(self.client.get(reverse('vente_list')), 'Aucune vente')

    def test_ventes_seulement_avec_statut_et_total(self):
        enregistree = _vente(operation_date=date(2026, 12, 18))
        annulee = _vente(operation_date=date(2026, 12, 17), est_annulee=True)
        corrigee = _vente(operation_date=date(2026, 12, 16))
        HistoriqueOperation.objects.create(operation=corrigee, action='modification', avant={'montant': '1'},
                                           apres={'montant': '2'}, date_action=corrigee.created_at)
        reprise = _vente(operation_date=date(2026, 12, 15))
        HistoriqueOperation.objects.create(operation=reprise, action='modification', avant={'produit': None},
                                           apres={'produit': 'Concombre'}, motif=MOTIF_REPRISE,
                                           date_action=reprise.created_at)
        Operation.objects.create(operation_type='depense', label='Essence', amount=Decimal('2000'),
                                 is_manual_amount=True, operation_date=date(2026, 12, 18), categorie=self.fonctionnement)
        avance = Operation.objects.create(operation_type='revenu', label='Avance', amount=Decimal('50000'),
                                          is_manual_amount=True, operation_date=date(2026, 12, 18))
        EngagementFinancier.objects.create(nature=EngagementFinancier.NATURE_CHOICES[0][0], reference_superviseur='S',
                                           montant_initial=Decimal('50000'), label='Avance',
                                           date_engagement=date(2026, 12, 18), operation_generee=avance)

        reponse = self.client.get(reverse('vente_list'))

        self.assertEqual(list(reponse.context['page']), [enregistree, annulee, corrigee, reprise])
        self.assertEqual(reponse.context['total'], Decimal('97500') * 3)
        statuts = {v.pk: v.nb_modifications for v in reponse.context['page']}
        self.assertEqual((statuts[corrigee.pk], statuts[reprise.pk]), (1, 0))
        self.assertContains(reponse, 'Annulée')
        self.assertContains(reponse, 'Corrigée')
        self.assertEqual(self.client.get(reverse('vente_detail', args=[avance.pk])).status_code, 404)

    def test_recherche_et_mois(self):
        concombre = _vente(operation_date=date(2026, 12, 18))
        gombo = _vente(operation_date=date(2026, 11, 3), produit_vendu=_produit('Gombo'), note='marché de Ségou')
        self.assertEqual(list(self.client.get(reverse('vente_list'), {'q': 'gombo'}).context['page']), [gombo])
        self.assertEqual(list(self.client.get(reverse('vente_list'), {'q': 'ségou'}).context['page']), [gombo])
        reponse = self.client.get(reverse('vente_list'), {'mois': '2026-12'})
        self.assertEqual(list(reponse.context['page']), [concombre])

    def test_detail_avec_historique(self):
        vente = _vente()
        self.client.post(reverse('vente_update', args=[vente.pk]), {
            'produit_vendu': vente.produit_vendu_id, 'quantity': '5', 'unit_price': '1900',
            'operation_date': '2026-12-07', 'motif': 'erreur de prix'})
        reponse = self.client.get(reverse('vente_detail', args=[vente.pk]))
        self.assertContains(reponse, 'erreur de prix')
        self.assertContains(reponse, 'Corriger la vente')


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


class MigrationRepriseVentesTests(TransactionTestCase):
    """Migration 0015 : chaque vente en texte libre est reliée à un produit de la liste unique, reconnu dans son
    libellé (fautes connues comprises) ; un produit déjà connu est repris, la reprise est inscrite à l'historique."""

    avant = [('finance', '0014_operation_produit_vendu')]
    apres = [('finance', '0015_reprise_ventes_texte_libre')]

    def tearDown(self):
        MigrationExecutor(connection).migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())

    def test_reprise(self):
        executeur = MigrationExecutor(connection)
        executeur.migrate(self.avant)
        anciennes = executeur.loader.project_state(self.avant).apps
        Operation_ = anciennes.get_model('finance', 'Operation')
        Produit_ = anciennes.get_model('cessions', 'ProduitAgricole')
        concombre = Produit_.objects.create(nom='concombre')

        def vente(label, type_='revenu'):
            return Operation_.objects.create(operation_type=type_, label=label, quantity=1, unit_price=100,
                                             amount=100, operation_date=date(2026, 7, 6))

        faute = vente('Vente de conbre')
        aubergine = vente("Vente d'aubergine")
        mais = vente('Vente de maïs')
        glace = vente('Vente de glace  du 1er au 13 juillet')
        inconnue = vente('Vente de choux')
        depense = vente('Achat de concombre', 'depense')

        executeur = MigrationExecutor(connection)
        executeur.loader.build_graph()
        executeur.migrate(self.apres)
        nouvelles = executeur.loader.project_state(self.apres).apps
        Operation_ = nouvelles.get_model('finance', 'Operation')
        Historique_ = nouvelles.get_model('finance', 'HistoriqueOperation')

        def produit(op):
            p = Operation_.objects.get(pk=op.pk).produit_vendu
            return p.nom if p else None

        self.assertEqual(produit(faute), 'concombre')
        self.assertEqual(Operation_.objects.get(pk=faute.pk).produit_vendu_id, concombre.pk)
        self.assertEqual((produit(aubergine), produit(mais), produit(glace)), ('Aubergine', 'Maïs', 'Glace'))
        self.assertIsNone(produit(inconnue))
        self.assertIsNone(produit(depense))
        self.assertEqual(Operation_.objects.get(pk=glace.pk).label, 'Vente de glace  du 1er au 13 juillet')
        self.assertEqual(Historique_.objects.filter(motif=MOTIF_REPRISE).count(), 4)


class MigrationRetraitDuStockTests(TransactionTestCase):
    """Migration 0016 : les catégories « les deux » et « stock » deviennent des catégories de dépenses ; produits
    suivis et répartition disparaissent."""

    avant = [('finance', '0015_reprise_ventes_texte_libre')]
    apres = [('finance', '0016_retirer_stock_et_repartition')]

    def tearDown(self):
        MigrationExecutor(connection).migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())

    def test_categories_en_depenses(self):
        executeur = MigrationExecutor(connection)
        executeur.migrate(self.avant)
        Categorie_ = executeur.loader.project_state(self.avant).apps.get_model('finance', 'Categorie')
        for nom, usage in (('Matériel', 'both'), ('Sachets', 'stock'), ('Personnel', 'depense'), ('Revenus', 'revenu')):
            Categorie_.objects.create(nom=nom, usage_type=usage)

        executeur = MigrationExecutor(connection)
        executeur.loader.build_graph()
        executeur.migrate(self.apres)
        Categorie_ = executeur.loader.project_state(self.apres).apps.get_model('finance', 'Categorie')

        self.assertEqual(dict(Categorie_.objects.values_list('nom', 'usage_type')),
                         {'Matériel': 'depense', 'Sachets': 'depense', 'Personnel': 'depense', 'Revenus': 'revenu'})

