"""API (/api/) réservée à DAMS Distribution : la clé partagée est exigée partout, en lecture comme en écriture.
/health public pour la supervision."""
from django.test import TestCase, override_settings

from users.models import User

LECTURES = (
    '/api/dashboard/', '/api/operations/', '/api/categories/', '/api/rapports/', '/api/superviseurs/',
    '/api/cultures/', '/api/cultures/rapports/', '/api/cultures/connaissances/', '/api/cessions/',
    '/api/cessions/dashboard/', '/api/engagements/', '/api/engagements/dashboard/',
)


@override_settings(DAMS_DISTRIBUTION_API_KEY='cle-test')
class CleApiTests(TestCase):

    def test_sans_cle_refuse(self):
        for url in LECTURES:
            self.assertEqual(self.client.get(url).status_code, 403, url)

    def test_mauvaise_cle_refusee(self):
        for url in LECTURES:
            self.assertEqual(self.client.get(url, HTTP_X_API_KEY='autre').status_code, 403, url)

    def test_une_session_ne_suffit_pas(self):
        self.client.force_login(User.objects.create_user(phone_number='70000001', password='x', type_user='finance'))
        self.assertEqual(self.client.get('/api/dashboard/').status_code, 403)

    def test_avec_la_cle(self):
        for url in LECTURES:
            self.assertEqual(self.client.get(url, HTTP_X_API_KEY='cle-test').status_code, 200, url)

    @override_settings(DAMS_DISTRIBUTION_API_KEY='')
    def test_sans_cle_configuree_tout_est_refuse(self):
        self.assertEqual(self.client.get('/api/dashboard/', HTTP_X_API_KEY='').status_code, 403)


class SanteTests(TestCase):

    def test_health_public_sans_donnee(self):
        reponse = self.client.get('/health')
        self.assertEqual((reponse.status_code, reponse.json()), (200, {'statut': 'ok'}))
