"""
URL configuration for dams_champs project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include

from users.views import login_view
from interface import views_pwa
from interface.views import MotDePasseView, accueil, historique

urlpatterns = [
    path('admin/', admin.site.urls ),
    path('', login_view, name='login' ),
    path('accueil/', accueil, name='accueil'),
    path('historique/', historique, name='historique'),
    path('mot-de-passe/', MotDePasseView.as_view(), name='mot_de_passe'),
    # PWA : service worker à la racine (portée = tout le site), manifeste, page « hors ligne ». Publiques, sans donnée.
    path('sw.js', views_pwa.service_worker, name='pwa_service_worker'),
    path('manifest.webmanifest', views_pwa.manifeste, name='pwa_manifeste'),
    path('hors-ligne/', views_pwa.hors_ligne, name='pwa_hors_ligne'),
    path('health', views_pwa.sante, name='sante'),
    path('users/', include('users.urls') ),
    path('finance/', include('finance.urls')),
    path('rapports/', include('rapports.urls')),
    path('cultures/', include('cultures.urls')),
    path('engagements/', include('engagements.urls')),
    path('cessions/', include('cessions.urls')),

    # API réservée à DAMS Distribution, version 1 (dams_champs/api_urls.py)
    path('api/v1/', include('dams_champs.api_urls')),
]
