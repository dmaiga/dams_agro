"""Rapports du responsable technique (lot 3.1) : accès, isolation, rapport du jour avec ses agents, liste, détail."""
from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rapports.models import ParticipationAgent, RapportJournalier
from users.models import Agent, User


def _user(tel, type_user='superviseur'):
    return User.objects.create_user(phone_number=tel, password='x', type_user=type_user)


def _donnees(agents=(), **rapport):
    """POST du rapport du jour : `agents` = [(agent, present, implication, maitrise, observation)]."""
    donnees = {
        'date': timezone.localdate().isoformat(),
        'activite_realisee': 'Irrigation du maïs',
        'probleme': '', 'solution': '', 'resultat_obtenu': '',
        'presence-TOTAL_FORMS': str(len(agents)), 'presence-INITIAL_FORMS': str(len(agents)),
        'presence-MIN_NUM_FORMS': '0', 'presence-MAX_NUM_FORMS': '1000',
    }
    for i, (agent, present, implication, maitrise, observation) in enumerate(agents):
        donnees[f'presence-{i}-agent'] = str(agent.pk)
        if present:
            donnees[f'presence-{i}-present'] = 'on'
        donnees[f'presence-{i}-implication'] = str(implication)
        donnees[f'presence-{i}-maitrise'] = str(maitrise)
        donnees[f'presence-{i}-observation'] = observation
    donnees.update(rapport)
    return donnees


class AccesTests(TestCase):

    def test_responsable_financier_refuse(self):
        self.client.force_login(_user('70000001', 'finance'))
        for url in (reverse('rapport_list'), reverse('rapport_create')):
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_anonyme_renvoye_vers_la_connexion(self):
        self.assertEqual(self.client.get(reverse('rapport_list')).status_code, 302)

    def test_rapport_d_un_autre_superviseur_introuvable(self):
        autre = RapportJournalier.objects.create(superviseur=_user('70000009'), date=date(2026, 12, 1),
                                                 activite_realisee='Semis')
        self.client.force_login(_user('70000002'))
        self.assertEqual(self.client.get(reverse('rapport_detail', args=[autre.pk])).status_code, 404)


class RapportDuJourTests(TestCase):

    def setUp(self):
        self.technicien = _user('70000002')
        self.client.force_login(self.technicien)
        self.sekou = Agent.objects.create(superviseur=self.technicien, prenom='Sékou', nom='Diarra')
        self.mariam = Agent.objects.create(superviseur=self.technicien, prenom='Mariam', nom='Coulibaly')
        self.url = reverse('rapport_create')

    def test_propose_seulement_les_agents_actifs_du_technicien(self):
        Agent.objects.create(superviseur=self.technicien, prenom='Inactif', nom='Z', actif=False)
        Agent.objects.create(superviseur=_user('70000009'), prenom='Autre', nom='Y')
        reponse = self.client.get(self.url)
        proposes = [f.agent_affiche() for f in reponse.context['presences']]
        self.assertEqual(proposes, [self.mariam, self.sekou])

    def test_enregistre_le_rapport_et_les_agents_presents(self):
        reponse = self.client.post(self.url, _donnees([
            (self.sekou, True, 4, 3, 'Très attentif au dosage.'),
            (self.mariam, False, 3, 3, ''),
        ], probleme='Pompe en panne'))
        rapport = RapportJournalier.objects.get()
        self.assertRedirects(reponse, reverse('rapport_detail', args=[rapport.pk]))
        self.assertEqual((rapport.superviseur, rapport.probleme), (self.technicien, 'Pompe en panne'))
        participation = ParticipationAgent.objects.get()
        self.assertEqual((participation.agent, participation.implication, participation.maitrise),
                         (self.sekou, 4, 3))
        self.assertEqual(participation.observation, 'Très attentif au dosage.')

    def test_rapport_sans_agent_accepte(self):
        self.client.post(self.url, _donnees())
        self.assertEqual(RapportJournalier.objects.get().participants.count(), 0)

    def test_activite_obligatoire(self):
        reponse = self.client.post(self.url, _donnees(activite_realisee=''))
        self.assertContains(reponse, "Écrivez l&#x27;activité réalisée pour continuer.")
        self.assertFalse(RapportJournalier.objects.exists())

    def test_date_dans_le_futur_refusee(self):
        demain = (timezone.localdate() + timedelta(days=1)).isoformat()
        reponse = self.client.post(self.url, _donnees(date=demain))
        self.assertContains(reponse, 'ne peut pas être dans le futur')
        self.assertFalse(RapportJournalier.objects.exists())

    def test_agent_d_un_autre_superviseur_refuse(self):
        etranger = Agent.objects.create(superviseur=_user('70000009'), prenom='Autre', nom='Y')
        self.client.post(self.url, _donnees([(etranger, True, 3, 3, '')]))
        self.assertFalse(RapportJournalier.objects.exists())

    def test_agent_inactif_refuse(self):
        self.sekou.actif = False
        self.sekou.save()
        self.client.post(self.url, _donnees([(self.sekou, True, 3, 3, '')]))
        self.assertFalse(RapportJournalier.objects.exists())

    def test_agent_en_double_refuse(self):
        reponse = self.client.post(self.url, _donnees([(self.sekou, True, 3, 3, ''), (self.sekou, True, 4, 4, '')]))
        self.assertContains(reponse, "Un agent ne figure qu&#x27;une fois")
        self.assertFalse(RapportJournalier.objects.exists())

    def test_note_hors_echelle_refusee_sans_rien_enregistrer(self):
        self.client.post(self.url, _donnees([(self.sekou, True, 6, 3, '')]))
        self.assertFalse(RapportJournalier.objects.exists())
        self.assertFalse(ParticipationAgent.objects.exists())


class ListeEtDetailTests(TestCase):

    def setUp(self):
        self.technicien = _user('70000002')
        self.client.force_login(self.technicien)

    def _rapport(self, jour, activite='Irrigation', superviseur=None):
        return RapportJournalier.objects.create(superviseur=superviseur or self.technicien, date=jour,
                                                activite_realisee=activite)

    def test_liste_vide(self):
        self.assertContains(self.client.get(reverse('rapport_list')), "Vous n'avez pas encore écrit de rapport.")

    def test_liste_seulement_mes_rapports_du_plus_recent_avec_statut(self):
        ancien = self._rapport(date(2026, 11, 3))
        recent = self._rapport(date(2026, 12, 18))
        agent = Agent.objects.create(superviseur=self.technicien, prenom='Sékou', nom='Diarra')
        ParticipationAgent.objects.create(rapport=recent, agent=agent)
        self._rapport(date(2026, 12, 19), superviseur=_user('70000009'))

        reponse = self.client.get(reverse('rapport_list'))

        self.assertEqual(list(reponse.context['page']), [recent, ancien])
        self.assertContains(reponse, '1 agent')
        self.assertContains(reponse, 'Agent à noter')

    def test_recherche_et_filtre_par_mois(self):
        self._rapport(date(2026, 12, 18), 'Irrigation du maïs')
        desherbage = self._rapport(date(2026, 12, 17), "Désherbage de l'arachide")
        novembre = self._rapport(date(2026, 11, 3), "Désherbage de l'oignon")

        reponse = self.client.get(reverse('rapport_list'), {'q': 'désherbage'})
        self.assertEqual(set(reponse.context['page']), {desherbage, novembre})
        reponse = self.client.get(reverse('rapport_list'), {'q': 'désherbage', 'mois': '2026-12'})
        self.assertEqual(list(reponse.context['page']), [desherbage])
        reponse = self.client.get(reverse('rapport_list'), {'mois': 'n-importe-quoi'})
        self.assertEqual(reponse.context['page'].paginator.count, 3)

    def test_pagination_garde_les_filtres(self):
        for i in range(25):
            self._rapport(date(2026, 12, 1) + timedelta(days=i % 20))
        reponse = self.client.get(reverse('rapport_list'), {'mois': '2026-12', 'page': '2'})
        self.assertEqual(len(reponse.context['page']), 5)
        self.assertContains(reponse, '?mois=2026-12&amp;page=1')

    def test_detail_avec_les_notes_en_clair(self):
        rapport = self._rapport(date(2026, 12, 18))
        agent = Agent.objects.create(superviseur=self.technicien, prenom='Sékou', nom='Diarra')
        ParticipationAgent.objects.create(rapport=rapport, agent=agent, implication=4, maitrise=3,
                                          observation='Apprend vite.')
        reponse = self.client.get(reverse('rapport_detail', args=[rapport.pk]))
        self.assertContains(reponse, 'Implication 4 (Très bonne), maîtrise 3 (Autonome)')
        self.assertContains(reponse, 'Apprend vite.')
