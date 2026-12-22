"""PWA de DAMS Agro (reprise de celle de dams) : manifeste, service worker, page « hors ligne ».

Ces trois vues sont **publiques** : le navigateur les charge sans session, et elles ne contiennent aucune donnée. Le
service worker est servi à la racine (`/sw.js`) pour que sa portée couvre tout le site.

Hors ligne léger seulement : on met en cache la coque (CSS, police, icônes, scripts) et la page « hors ligne » ;
**jamais une page avec des données**. Les pages passent toujours par le réseau.
"""
import hashlib
import json
from functools import lru_cache

from django.contrib.staticfiles import finders
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.template.loader import get_template, render_to_string
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.http import require_GET

# Fichiers de la coque mis en cache à l'installation. La version du cache est l'empreinte de leur contenu et de celui
# du service worker : un déploiement qui en change un produit un nouveau cache et le message « nouvelle version ».
COQUE = (
    'theme/agro.css',
    'theme/vendor/hanken-grotesk.css',
    'theme/vendor/fonts/hanken-grotesk-latin-400-normal.woff2',
    'theme/vendor/fonts/hanken-grotesk-latin-600-normal.woff2',
    'theme/vendor/fonts/hanken-grotesk-latin-700-normal.woff2',
    'theme/vendor/fontawesome/css/all.min.css',
    'theme/vendor/fontawesome/webfonts/fa-solid-900.woff2',
    'interface/pwa.js',
    'interface/voir-plus.js',
    'interface/envoi-en-cours.js',
    'interface/voir-mot-de-passe.js',
    'interface/searchable-select.js',
    'interface/interrupteur.js',
    'interface/pwa/icone-192.png',
)

GABARIT_SW = 'interface/pwa/sw.js'


@lru_cache(maxsize=1)
def version_coque():
    empreinte = hashlib.sha256()
    for chemin in COQUE:
        trouve = finders.find(chemin)
        if trouve:
            with open(trouve, 'rb') as f:
                empreinte.update(f.read())
    empreinte.update(get_template(GABARIT_SW).template.source.encode())
    return empreinte.hexdigest()[:12]


@require_GET
def manifeste(request):
    donnees = {
        'name': "DAMS Agro",
        'short_name': "DAMS Agro",
        'description': "Ventes, dépenses et envois du champ ; rapports et agents du responsable technique.",
        'lang': 'fr',
        'start_url': reverse('login'),
        'scope': '/',
        'display': 'standalone',
        'orientation': 'portrait',
        'background_color': '#d8eaec',
        'theme_color': '#0075a1',
        'icons': [
            {'src': static('interface/pwa/icone-192.png'), 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
            {'src': static('interface/pwa/icone-512.png'), 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
            {'src': static('interface/pwa/icone-maskable-512.png'), 'sizes': '512x512', 'type': 'image/png',
             'purpose': 'maskable'},
        ],
    }
    reponse = JsonResponse(donnees, json_dumps_params={'ensure_ascii': False})
    reponse['Content-Type'] = 'application/manifest+json'
    return reponse


@require_GET
def service_worker(request):
    contenu = render_to_string(GABARIT_SW, {'reglages': json.dumps({
        'version': version_coque(),
        'coque': [static(c) for c in COQUE],
        'horsLigne': reverse('pwa_hors_ligne'),
        'prefixeStatic': static(''),
    })})
    reponse = HttpResponse(contenu, content_type='application/javascript; charset=utf-8')
    reponse['Cache-Control'] = 'no-cache'          # le navigateur revérifie le service worker à chaque visite
    return reponse


@require_GET
def hors_ligne(request):
    return render(request, 'interface/pwa/hors_ligne.html')


@require_GET
def sante(request):
    """/health : public et minimal (aucune donnée), pour la supervision. 200 si la base répond, 503 sinon."""
    from django.db import connection
    from django.http import JsonResponse
    try:
        with connection.cursor() as curseur:
            curseur.execute('SELECT 1')
    except Exception:  # noqa: BLE001 — toute panne de base rend 503, sans détail
        return JsonResponse({'statut': 'base indisponible'}, status=503)
    return JsonResponse({'statut': 'ok'})
