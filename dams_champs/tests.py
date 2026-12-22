"""API (/api/) réservée à DAMS Distribution : la clé partagée est exigée partout, en lecture comme en écriture.
/health public pour la supervision."""
from django.test import TestCase, override_settings

from users.models import User

LECTURES = (
    '/api/v1/dashboard/', '/api/v1/operations/', '/api/v1/categories/', '/api/v1/rapports/', '/api/v1/superviseurs/',
    '/api/v1/cultures/', '/api/v1/cultures/rapports/', '/api/v1/cultures/connaissances/', '/api/v1/cessions/',
    '/api/v1/cessions/dashboard/', '/api/v1/engagements/', '/api/v1/engagements/dashboard/',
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
        self.assertEqual(self.client.get('/api/v1/dashboard/').status_code, 403)

    def test_avec_la_cle(self):
        for url in LECTURES:
            self.assertEqual(self.client.get(url, HTTP_X_API_KEY='cle-test').status_code, 200, url)

    @override_settings(DAMS_DISTRIBUTION_API_KEY='')
    def test_sans_cle_configuree_tout_est_refuse(self):
        self.assertEqual(self.client.get('/api/v1/dashboard/', HTTP_X_API_KEY='').status_code, 403)


class SanteTests(TestCase):

    def test_health_public_sans_donnee(self):
        reponse = self.client.get('/health')
        self.assertEqual((reponse.status_code, reponse.json()), (200, {'statut': 'ok'}))


@override_settings(DAMS_DISTRIBUTION_API_KEY='cle-test')
class VersionEtSchemaTests(TestCase):

    def test_l_ancienne_adresse_sans_version_n_existe_plus(self):
        self.assertEqual(self.client.get('/api/dashboard/', HTTP_X_API_KEY='cle-test').status_code, 404)

    def test_schema_openapi_reserve_a_la_cle(self):
        self.assertEqual(self.client.get('/api/v1/schema/').status_code, 403)
        reponse = self.client.get('/api/v1/schema/', {'format': 'json'}, HTTP_X_API_KEY='cle-test')
        self.assertEqual(reponse.status_code, 200)
        schema = reponse.json()
        self.assertEqual(schema['info']['version'], '1')
        self.assertIn('/api/v1/dashboard/', schema['paths'])
        self.assertNotIn('/api/v1/schema/', schema['paths'])

    def test_reponses_en_json_seulement(self):
        reponse = self.client.get('/api/v1/categories/', HTTP_X_API_KEY='cle-test', HTTP_ACCEPT='text/html')
        self.assertEqual(reponse.status_code, 406)

