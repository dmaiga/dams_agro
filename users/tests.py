"""Agents du responsable technique (lot 3.1) : accès, isolation, liste avec recherche et statut, ajout, modification."""
from django.test import TestCase
from django.urls import reverse

from users.models import Agent, User


def _user(tel, type_user='superviseur'):
    return User.objects.create_user(phone_number=tel, password='x', type_user=type_user)


class AgentsTests(TestCase):

    def setUp(self):
        self.technicien = _user('70000002')
        self.client.force_login(self.technicien)

    def _agent(self, prenom, nom, superviseur=None, **autres):
        return Agent.objects.create(superviseur=superviseur or self.technicien, prenom=prenom, nom=nom, **autres)

    def test_responsable_financier_refuse(self):
        self.client.force_login(_user('70000001', 'finance'))
        for url in (reverse('agent_list'), reverse('agent_create')):
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_agent_d_un_autre_superviseur_introuvable(self):
        autre = self._agent('Autre', 'Y', superviseur=_user('70000009'))
        self.assertEqual(self.client.get(reverse('agent_update', args=[autre.pk])).status_code, 404)
        self.client.post(reverse('agent_update', args=[autre.pk]), {'prenom': 'Pris', 'nom': 'Y', 'actif': 'on'})
        autre.refresh_from_db()
        self.assertEqual(autre.prenom, 'Autre')

    def test_liste_vide(self):
        self.assertContains(self.client.get(reverse('agent_list')), 'Aucun agent')

    def test_liste_actifs_par_defaut_puis_inactifs_et_tous(self):
        sekou = self._agent('Sékou', 'Diarra', telephone='76123456')
        fatou = self._agent('Fatoumata', 'Traoré', actif=False)
        self._agent('Autre', 'Y', superviseur=_user('70000009'))

        self.assertEqual(list(self.client.get(reverse('agent_list')).context['page']), [sekou])
        reponse = self.client.get(reverse('agent_list'), {'statut': 'inactifs'})
        self.assertEqual(list(reponse.context['page']), [fatou])
        reponse = self.client.get(reverse('agent_list'), {'statut': 'tous'})
        self.assertEqual(list(reponse.context['page']), [sekou, fatou])

    def test_recherche_par_nom_ou_telephone(self):
        sekou = self._agent('Sékou', 'Diarra', telephone='76123456')
        self._agent('Mariam', 'Coulibaly')
        self.assertEqual(list(self.client.get(reverse('agent_list'), {'q': 'diarra'}).context['page']), [sekou])
        self.assertEqual(list(self.client.get(reverse('agent_list'), {'q': '7612'}).context['page']), [sekou])

    def test_ajout_rattache_l_agent_au_technicien(self):
        reponse = self.client.post(reverse('agent_create'), {'prenom': 'Mariam', 'nom': 'Coulibaly', 'actif': 'on'})
        self.assertRedirects(reponse, reverse('agent_list'))
        agent = Agent.objects.get()
        self.assertEqual((agent.superviseur, agent.actif), (self.technicien, True))

    def test_ajout_sans_nom_refuse(self):
        reponse = self.client.post(reverse('agent_create'), {'prenom': 'Mariam', 'nom': ''})
        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(Agent.objects.exists())

    def test_modification_garde_l_agent_actif(self):
        agent = self._agent('Mariam', 'Coulibaly')
        self.client.post(reverse('agent_update', args=[agent.pk]),
                         {'prenom': 'Mariam', 'nom': 'Coulibaly', 'telephone': '66451290'})
        agent.refresh_from_db()
        self.assertEqual((agent.telephone, agent.actif), ('66451290', True))

    def test_desactiver_puis_reactiver(self):
        agent = self._agent('Mariam', 'Coulibaly')
        reponse = self.client.post(reverse('agent_activer', args=[agent.pk]), {'actif': '0'})
        self.assertRedirects(reponse, reverse('agent_update', args=[agent.pk]))
        agent.refresh_from_db()
        self.assertFalse(agent.actif)
        self.assertContains(self.client.get(reverse('agent_update', args=[agent.pk])), "Réactiver l'agent")
        self.client.post(reverse('agent_activer', args=[agent.pk]), {'actif': '1'})
        agent.refresh_from_db()
        self.assertTrue(agent.actif)

    def test_desactiver_l_agent_d_un_autre_superviseur_introuvable(self):
        autre = self._agent('Autre', 'Y', superviseur=_user('70000009'))
        self.assertEqual(self.client.post(reverse('agent_activer', args=[autre.pk]), {'actif': '0'}).status_code, 404)
        self.assertEqual(self.client.get(reverse('agent_activer', args=[autre.pk])).status_code, 405)


class ConnexionTests(TestCase):
    """Page de connexion (thème Antarès, page de démarrage de la PWA) : accueil selon le rôle ou page demandée."""

    def setUp(self):
        self.compte = _user('70000001', 'finance')
        self.compte.set_password('secret-champ')
        self.compte.save()

    def _connecter(self, **autres):
        return self.client.post(reverse('login'), {'phone_number': '70000001', 'password': 'secret-champ', **autres})

    def test_page_au_theme_de_l_interface(self):
        reponse = self.client.get(reverse('login'))
        self.assertContains(reponse, 'data-theme="antares"')
        self.assertContains(reponse, 'voir-mot-de-passe.js')
        self.assertNotContains(reponse, 'bootstrap')

    def test_connexion_mene_a_l_accueil(self):
        self.assertRedirects(self._connecter(), reverse('accueil'))

    def test_connexion_mene_a_la_page_demandee(self):
        self.assertRedirects(self._connecter(next=reverse('vente_list')), reverse('vente_list'))

    def test_page_demandee_hors_du_site_ignoree(self):
        self.assertRedirects(self._connecter(next='https://ailleurs.example/piege'), reverse('accueil'))

    def test_mauvais_mot_de_passe(self):
        reponse = self.client.post(reverse('login'), {'phone_number': '70000001', 'password': 'faux'})
        self.assertContains(reponse, 'Numéro de téléphone ou mot de passe incorrect.')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_deja_connecte_va_a_l_accueil(self):
        self.client.force_login(self.compte)
        self.assertRedirects(self.client.get(reverse('login')), reverse('accueil'))
