from datetime import date
from decimal import Decimal
from unittest.mock import patch

import requests
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from cessions.models import Cession, ProduitAgricole
from cessions.services import annuler_cession, construire_payload, produit_par_nom, transmettre_cession
from finance.models import Operation
from finance.services import totaux
from users.models import User

URL_DAMS = 'https://dams-distribution.example/api/cessions/'


class _Reponse:
    """Réponse HTTP minimale pour simuler DAMS Distribution."""

    def __init__(self, status_code=200, corps=None):
        self.status_code = status_code
        self._corps = corps or {}

    def json(self):
        return self._corps

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(response=self)


class CessionModelTests(TestCase):

    def setUp(self):
        self.produit = ProduitAgricole.objects.create(nom='Concombre')

    def _creer_cession(self):
        return Cession.objects.create(
            produit=self.produit,
            quantite=Decimal('100'),
            prix_cession=Decimal('250.00'),
            date_cession=date(2026, 8, 1),
        )

    def test_idempotency_key_generee_automatiquement(self):
        cession = self._creer_cession()
        self.assertIsNotNone(cession.idempotency_key)

    def test_deux_cessions_ont_des_idempotency_key_distinctes(self):
        cession_1 = self._creer_cession()
        cession_2 = self._creer_cession()
        self.assertNotEqual(cession_1.idempotency_key, cession_2.idempotency_key)

    def test_creation_ne_cree_aucune_operation(self):
        self.assertEqual(Operation.objects.count(), 0)
        self._creer_cession()
        self.assertEqual(Operation.objects.count(), 0)

    def test_creation_ne_modifie_pas_le_solde(self):
        def solde_actuel():
            return totaux(Operation.objects.all())['resultat']

        solde_avant = solde_actuel()
        self._creer_cession()
        self.assertEqual(solde_actuel(), solde_avant)

    def test_statut_par_defaut_est_locale(self):
        cession = self._creer_cession()
        self.assertEqual(cession.statut, Cession.STATUT_LOCALE)


class CessionTransmissionTests(TestCase):

    def setUp(self):
        self.produit = ProduitAgricole.objects.create(nom='Concombre')
        self.cession = Cession.objects.create(
            produit=self.produit,
            quantite=Decimal('100'),
            prix_cession=Decimal('250.00'),
            date_cession=date(2026, 8, 1),
        )

    def test_payload_contient_les_champs_attendus(self):
        payload = construire_payload(self.cession)

        self.assertEqual(payload['idempotency_key'], str(self.cession.idempotency_key))
        self.assertEqual(payload['produit'], 'concombre')
        self.assertEqual(payload['produit_id'], self.produit.pk)
        self.assertEqual(payload['unite'], 'unité')
        self.assertEqual(payload['quantite'], '100')
        self.assertEqual(payload['prix_cession'], '250.00')
        self.assertEqual(payload['date_cession'], '2026-08-01')

    @override_settings(DAMS_DISTRIBUTION_CESSIONS_URL='')
    def test_transmission_echoue_proprement_si_url_non_configuree(self):
        with patch('cessions.services.requests.post') as mock_post:
            resultat = transmettre_cession(self.cession)

        mock_post.assert_not_called()
        self.assertFalse(resultat)
        self.cession.refresh_from_db()
        self.assertEqual(self.cession.statut, Cession.STATUT_ECHEC)
        # La cession reste bien acquise localement malgré l'échec.
        self.assertTrue(Cession.objects.filter(pk=self.cession.pk).exists())

    @override_settings(DAMS_DISTRIBUTION_CESSIONS_URL='https://dams-distribution.example/api/cessions/')
    def test_erreur_reseau_ne_supprime_pas_la_cession_locale(self):
        with patch(
            'cessions.services.requests.post',
            side_effect=requests.ConnectionError('boom'),
        ):
            resultat = transmettre_cession(self.cession)

        self.assertFalse(resultat)
        self.cession.refresh_from_db()
        self.assertEqual(self.cession.statut, Cession.STATUT_ECHEC)
        self.assertIn('injoignable', self.cession.derniere_erreur)
        self.assertTrue(Cession.objects.filter(pk=self.cession.pk).exists())

    @override_settings(DAMS_DISTRIBUTION_CESSIONS_URL='https://dams-distribution.example/api/cessions/')
    def test_transmission_reussie_marque_le_statut_transmise(self):
        mock_response = type('Resp', (), {'raise_for_status': lambda self: None})()

        with patch('cessions.services.requests.post', return_value=mock_response):
            resultat = transmettre_cession(self.cession)

        self.assertTrue(resultat)
        self.cession.refresh_from_db()
        self.assertEqual(self.cession.statut, Cession.STATUT_TRANSMISE)
        self.assertIsNotNone(self.cession.transmise_le)


@override_settings(DAMS_DISTRIBUTION_API_KEY='cle-test')
class CessionAPITests(TestCase):

    def setUp(self):
        self.client.defaults['HTTP_X_API_KEY'] = 'cle-test'
        self.produit = ProduitAgricole.objects.create(nom='Concombre')
        self.cession = Cession.objects.create(
            produit=self.produit,
            quantite=Decimal('100'),
            prix_cession=Decimal('250.00'),
            date_cession=date(2026, 8, 1),
        )

    def test_liste_api_cessions(self):
        response = self.client.get('/api/v1/cessions/')

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['idempotency_key'], str(self.cession.idempotency_key))
        self.assertEqual(data[0]['produit_nom'], 'concombre')

    def test_detail_api_cession(self):
        response = self.client.get(f'/api/v1/cessions/{self.cession.pk}/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], self.cession.pk)

    def test_dashboard_api_cessions(self):
        Cession.objects.create(
            produit=self.produit,
            quantite=Decimal('50'),
            prix_cession=Decimal('100.00'),
            date_cession=date(2026, 8, 2),
        )

        response = self.client.get('/api/v1/cessions/dashboard/')

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['nombre_cessions'], 2)
        self.assertEqual(Decimal(str(data['quantite_totale'])), Decimal('150'))
        # 100 * 250.00 + 50 * 100.00 = 25000.00 + 5000.00
        self.assertEqual(Decimal(str(data['montant_total'])), Decimal('30000.00'))

    def test_dashboard_api_cessions_compte_toutes_les_statuts_sauf_annulee(self):
        for statut in (Cession.STATUT_ECHEC, Cession.STATUT_ANNULEE):
            Cession.objects.create(
                produit=self.produit,
                quantite=Decimal('10'),
                prix_cession=Decimal('10.00'),
                date_cession=date(2026, 8, 3),
                statut=statut,
            )

        response = self.client.get('/api/v1/cessions/dashboard/')

        self.assertEqual(response.json()['nombre_cessions'], 2)


class CessionErreurLisibleTests(TestCase):

    def setUp(self):
        produit = ProduitAgricole.objects.create(nom='Concombre')
        self.cession = Cession.objects.create(
            produit=produit, quantite=Decimal('10'), prix_cession=Decimal('100'), date_cession=date(2026, 8, 1))

    @override_settings(DAMS_DISTRIBUTION_CESSIONS_URL=URL_DAMS)
    def test_le_detail_de_dams_est_repris_en_clair(self):
        reponse = _Reponse(400, {'detail': 'Agent de réception introuvable.'})
        with patch('cessions.services.requests.post', return_value=reponse):
            self.assertFalse(transmettre_cession(self.cession))
        self.assertEqual(
            self.cession.derniere_erreur, 'Refusé par DAMS Distribution : Agent de réception introuvable.')

    @override_settings(DAMS_DISTRIBUTION_CESSIONS_URL=URL_DAMS)
    def test_cle_refusee(self):
        with patch('cessions.services.requests.post', return_value=_Reponse(403)):
            transmettre_cession(self.cession)
        self.assertIn("clé d'accès", self.cession.derniere_erreur)


class CessionAnnulationTests(TestCase):

    def setUp(self):
        produit = ProduitAgricole.objects.create(nom='Concombre')
        self.cession = Cession.objects.create(
            produit=produit, quantite=Decimal('10'), prix_cession=Decimal('100'), date_cession=date(2026, 8, 1),
            statut=Cession.STATUT_TRANSMISE)

    @override_settings(DAMS_DISTRIBUTION_CESSIONS_URL=URL_DAMS)
    def test_lot_retire_chez_dams(self):
        reponse = _Reponse(200, {'status': 'lot_retire'})
        with patch('cessions.services.requests.post', return_value=reponse) as appel:
            annulee, message = annuler_cession(self.cession)

        self.assertTrue(annulee)
        self.assertIn('lot a été retiré', message)
        self.assertEqual(appel.call_args.args[0], f'{URL_DAMS}{self.cession.idempotency_key}/annuler/')
        self.cession.refresh_from_db()
        self.assertEqual(self.cession.statut, Cession.STATUT_ANNULEE)
        self.assertIsNotNone(self.cession.annulee_le)

    @override_settings(DAMS_DISTRIBUTION_CESSIONS_URL=URL_DAMS)
    def test_refus_si_le_lot_a_servi(self):
        reponse = _Reponse(409, {'detail': 'Le lot a déjà été remis.'})
        with patch('cessions.services.requests.post', return_value=reponse):
            annulee, message = annuler_cession(self.cession)

        self.assertFalse(annulee)
        self.assertIn('Le lot a déjà été remis.', message)
        self.cession.refresh_from_db()
        self.assertEqual(self.cession.statut, Cession.STATUT_TRANSMISE)

    @override_settings(DAMS_DISTRIBUTION_CESSIONS_URL='')
    def test_sans_adresse_seul_un_envoi_non_transmis_s_annule(self):
        annulee, _ = annuler_cession(self.cession)
        self.assertFalse(annulee)

        Cession.objects.filter(pk=self.cession.pk).update(statut=Cession.STATUT_ECHEC)
        self.cession.refresh_from_db()
        annulee, _ = annuler_cession(self.cession)
        self.assertTrue(annulee)
        self.assertEqual(self.cession.statut, Cession.STATUT_ANNULEE)


@override_settings(DAMS_DISTRIBUTION_CESSIONS_URL='')
class CessionVuesTests(TestCase):

    def setUp(self):
        self.finance = User.objects.create_user(phone_number='70000001', password='x', type_user='finance')
        self.client.force_login(self.finance)
        self.produit = ProduitAgricole.objects.create(nom='Concombre')

    def _donnees(self, **autres):
        donnees = {'produit': self.produit.pk, 'quantite': '10', 'prix_cession': '100', 'date_cession': '2026-08-01'}
        donnees.update(autres)
        return donnees

    def test_nouveau_produit_cree_avec_son_unite(self):
        reponse = self.client.post(
            reverse('cession_create'), self._donnees(produit='', creer_produit='on', nouveau_produit='  piment ', unite='sac'))

        piment = ProduitAgricole.objects.get(nom='piment')
        self.assertRedirects(reponse, reverse('cession_detail', args=[Cession.objects.get().pk]))
        self.assertEqual(piment.unite, 'sac')
        self.assertEqual(Cession.objects.get().produit, piment)

    def test_nouveau_produit_deja_connu_reutilise(self):
        self.client.post(reverse('cession_create'), self._donnees(produit='', creer_produit='on', nouveau_produit='CONCOMBRE'))

        self.assertEqual(ProduitAgricole.objects.count(), 1)
        self.assertEqual(Cession.objects.get().produit, self.produit)

    def test_l_interrupteur_decide_entre_la_liste_et_le_nouveau_produit(self):
        self.assertContains(self.client.post(reverse('cession_create'), self._donnees(produit='')),
                            'Choisissez un produit dans la liste.')
        self.assertContains(self.client.post(reverse('cession_create'), self._donnees(creer_produit='on')),
                            'Tapez le nom du nouveau produit.')
        self.assertEqual(Cession.objects.count(), 0)
        # Interrupteur coupé : un nom tapé puis abandonné est ignoré, le produit de la liste compte.
        self.client.post(reverse('cession_create'), self._donnees(nouveau_produit='piment'))
        self.assertEqual(Cession.objects.get().produit, self.produit)
        self.assertFalse(ProduitAgricole.objects.filter(nom='piment').exists())

    def test_prix_de_vente_habituel_pour_conseiller_le_prix_de_cession(self):
        from finance.models import Operation as Op
        Op.objects.create(operation_type='revenu', label='Vente', quantity=1, unit_price=4000,
                          operation_date=date(2026, 7, 1), produit_vendu=self.produit)
        Op.objects.create(operation_type='revenu', label='Vente', quantity=1, unit_price=5000,
                          operation_date=date(2026, 8, 1), produit_vendu=self.produit)
        reponse = self.client.get(reverse('cession_create'))
        self.assertEqual(reponse.context['prix_habituels'], {str(self.produit.pk): 5000})

    def test_renvoyer_puis_annuler(self):
        self.client.post(reverse('cession_create'), self._donnees())
        cession = Cession.objects.get()
        self.assertEqual(cession.statut, Cession.STATUT_ECHEC)

        with override_settings(DAMS_DISTRIBUTION_CESSIONS_URL=URL_DAMS), \
                patch('cessions.services.requests.post', return_value=_Reponse(201)):
            self.client.post(reverse('cession_renvoyer', args=[cession.pk]))
        cession.refresh_from_db()
        self.assertEqual(cession.statut, Cession.STATUT_TRANSMISE)

        with override_settings(DAMS_DISTRIBUTION_CESSIONS_URL=URL_DAMS), \
                patch('cessions.services.requests.post', return_value=_Reponse(200, {'status': 'lot_retire'})):
            self.client.post(reverse('cession_annuler', args=[cession.pk]))
        cession.refresh_from_db()
        self.assertEqual(cession.statut, Cession.STATUT_ANNULEE)

    def test_refaire_un_envoi_annule_reprend_ses_valeurs(self):
        cession = Cession.objects.create(
            produit=self.produit, quantite=Decimal('12'), prix_cession=Decimal('90'), date_cession=date(2026, 8, 1),
            statut=Cession.STATUT_ANNULEE)

        form = self.client.get(reverse('cession_create'), {'depuis': cession.pk}).context['form']

        self.assertEqual(form.initial['quantite'], Decimal('12'))
        self.assertEqual(form.initial['produit'], self.produit.pk)
        self.assertEqual(form.initial['date_cession'], date(2026, 8, 1))

    def test_annuler_puis_renvoyer_rouvre_l_envoi(self):
        cession = Cession.objects.create(
            produit=self.produit, quantite=Decimal('12'), prix_cession=Decimal('90'), date_cession=date(2026, 8, 1),
            statut=Cession.STATUT_ECHEC)
        reponse = self.client.post(reverse('cession_annuler', args=[cession.pk]), {'refaire': '1'})
        self.assertRedirects(reponse, f"{reverse('cession_create')}?depuis={cession.pk}")
        cession.refresh_from_db()
        self.assertEqual(cession.statut, Cession.STATUT_ANNULEE)

    def test_renvoyer_et_annuler_menent_au_detail(self):
        cession = Cession.objects.create(
            produit=self.produit, quantite=Decimal('1'), prix_cession=Decimal('1'), date_cession=date(2026, 8, 1),
            statut=Cession.STATUT_ECHEC)
        self.assertRedirects(self.client.post(reverse('cession_renvoyer', args=[cession.pk])),
                             reverse('cession_detail', args=[cession.pk]))
        self.assertRedirects(self.client.post(reverse('cession_annuler', args=[cession.pk])),
                             reverse('cession_detail', args=[cession.pk]))
        self.assertContains(self.client.get(reverse('cession_detail', args=[cession.pk])), 'Refaire cet envoi')

    def test_onglets_et_recherche(self):
        parti = Cession.objects.create(produit=self.produit, quantite=1, prix_cession=1,
                                       date_cession=date(2026, 8, 2), statut=Cession.STATUT_TRANSMISE)
        echec = Cession.objects.create(produit=ProduitAgricole.objects.create(nom='gombo'), quantite=1,
                                       prix_cession=1, date_cession=date(2026, 8, 1), statut=Cession.STATUT_ECHEC)
        self.assertEqual(list(self.client.get(reverse('cession_list')).context['page']), [parti, echec])
        self.assertEqual(list(self.client.get(reverse('cession_list'), {'etat': 'echec'}).context['page']), [echec])
        self.assertEqual(list(self.client.get(reverse('cession_list'), {'etat': 'partis'}).context['page']), [parti])
        self.assertEqual(list(self.client.get(reverse('cession_list'), {'q': 'gom'}).context['page']), [echec])

    def test_liste_vide(self):
        self.assertContains(self.client.get(reverse('cession_list')), 'Aucun envoi')

    def test_liste_affiche_l_erreur_en_clair(self):
        Cession.objects.create(
            produit=self.produit, quantite=Decimal('1'), prix_cession=Decimal('1'), date_cession=date(2026, 8, 1),
            statut=Cession.STATUT_ECHEC, derniere_erreur='DAMS Distribution est injoignable.')

        self.assertContains(self.client.get(reverse('cession_list')), 'DAMS Distribution est injoignable.')

    def test_superviseur_refuse(self):
        cession = Cession.objects.create(
            produit=self.produit, quantite=Decimal('1'), prix_cession=Decimal('1'), date_cession=date(2026, 8, 1))
        superviseur = User.objects.create_user(phone_number='70000002', password='x', type_user='superviseur')
        self.client.force_login(superviseur)

        self.assertEqual(self.client.get(reverse('cession_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('cession_detail', args=[cession.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('cession_annuler', args=[cession.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('cession_renvoyer', args=[cession.pk])).status_code, 403)


class NomDuProduitTests(TestCase):
    """Gombo, GOMBO et gombo sont le même produit : nom enregistré en minuscules, affiché avec une majuscule."""

    def test_nom_enregistre_en_minuscules_et_affiche_pareil(self):
        produit = ProduitAgricole.objects.create(nom='  GOMBO   frais ')
        self.assertEqual((produit.nom, produit.nom_affiche, str(produit)), ('gombo frais', 'Gombo frais', 'Gombo frais'))
        self.assertEqual(produit.unite, 'unité')

    def test_quantite_avec_son_unite(self):
        glace = ProduitAgricole(nom='glace')
        self.assertEqual((glace.quantite_avec_unite(Decimal('8')), glace.quantite_avec_unite(Decimal('1'))),
                         ('8 unités', '1 unité'))
        self.assertEqual(ProduitAgricole(nom='mais', unite='kg').quantite_avec_unite(Decimal('16.50')), '16,5 kg')
        self.assertEqual(ProduitAgricole(nom='oignon', unite='sac').quantite_avec_unite(Decimal('3')), '3 sacs')

    def test_toutes_les_ecritures_donnent_le_meme_produit(self):
        gombo = produit_par_nom('Gombo')
        self.assertEqual(produit_par_nom('GOMBO'), gombo)
        self.assertEqual(produit_par_nom(' gombo '), gombo)
        self.assertEqual(ProduitAgricole.objects.count(), 1)


class MigrationNomsEtUniteTests(TransactionTestCase):
    """Migration 0004 : noms en minuscules, doublons de majuscules fusionnés (envois et ventes rattachés au plus
    ancien), « kg » devient « unité », les autres unités restent."""

    avant = [('cessions', '0003_unite_et_annulation'), ('finance', '0015_reprise_ventes_texte_libre')]
    apres = [('cessions', '0004_produit_minuscules_et_unite')]

    def tearDown(self):
        MigrationExecutor(connection).migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())

    def test_normalisation_et_fusion(self):
        executeur = MigrationExecutor(connection)
        executeur.migrate(self.avant)
        anciennes = executeur.loader.project_state(self.avant).apps
        Produit_ = anciennes.get_model('cessions', 'ProduitAgricole')
        Cession_ = anciennes.get_model('cessions', 'Cession')
        Operation_ = anciennes.get_model('finance', 'Operation')
        gombo = Produit_.objects.create(nom='Gombo', unite='kg')
        doublon = Produit_.objects.create(nom='GOMBO', unite='kg')
        oignon = Produit_.objects.create(nom='Oignon', unite='sac')
        envoi = Cession_.objects.create(produit=doublon, quantite=1, prix_cession=1, date_cession=date(2026, 12, 1))
        vente = Operation_.objects.create(operation_type='revenu', label='Vente', quantity=1, unit_price=1, amount=1,
                                          operation_date=date(2026, 12, 1), produit_vendu=doublon)

        executeur = MigrationExecutor(connection)
        executeur.loader.build_graph()
        executeur.migrate(self.apres)
        nouvelles = executeur.loader.project_state(self.apres).apps
        Produit_ = nouvelles.get_model('cessions', 'ProduitAgricole')

        self.assertEqual(sorted(Produit_.objects.values_list('nom', 'unite')), [('gombo', 'unité'), ('oignon', 'sac')])
        self.assertEqual(nouvelles.get_model('cessions', 'Cession').objects.get(pk=envoi.pk).produit_id, gombo.pk)
        self.assertEqual(nouvelles.get_model('finance', 'Operation').objects.get(pk=vente.pk).produit_vendu_id,
                         gombo.pk)
        self.assertEqual(Produit_.objects.get(pk=oignon.pk).nom, 'oignon')
