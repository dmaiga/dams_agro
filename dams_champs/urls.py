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
from finance.api_views import *
from rapports.api_views import *
from cultures.api_views import (
    FicheCultureListAPIView,
    FicheCultureDetailAPIView,
    BaseConnaissancesAPIView,
    RapportCultureListAPIView,
)
from engagements.api_views import (
    EngagementListCreateAPIView,
    EngagementDashboardAPIView,
    EngagementDetailAPIView,
    RemboursementListCreateAPIView,
)
from cessions.api_views import (
    CessionListAPIView,
    CessionDashboardAPIView,
    CessionDetailAPIView,
)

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
    path('users/', include('users.urls') ),
    path('finance/', include('finance.urls')),
    path('rapports/', include('rapports.urls')),
    path('cultures/', include('cultures.urls')),
    path('engagements/', include('engagements.urls')),
    path('cessions/', include('cessions.urls')),

    path(
        'api/dashboard/',
        DashboardAPIView.as_view()
    ),

    path(
        'api/operations/',
        OperationListAPIView.as_view()
    ),
    path(
    'api/operations/<int:pk>/',
    OperationDetailAPIView.as_view() ),
    
    path(
        'api/categories/',
        CategorieListAPIView.as_view(),
        name='api_categories'
    ),
    path(
        'api/produits/',
        ProduitListAPIView.as_view()
    ),

    path(
        'api/produits/<int:pk>/',
        ProduitDetailAPIView.as_view()
    ),

    path(
        'api/agents/',
        AgentPerformanceAPIView.as_view()
    ),
    
    path(
        "api/rapports/",
        RapportListAPIView.as_view(),
        
    ),

    path(
        "api/rapports/<int:pk>/",
        RapportDetailAPIView.as_view(),
        ),
    path(
        "api/superviseurs/",
        SuperviseurListAPIView.as_view(),
    ),

    path(
        "api/cultures/",
        FicheCultureListAPIView.as_view(),
    ),
    path(
        "api/cultures/connaissances/",
        BaseConnaissancesAPIView.as_view(),
    ),
    path(
        "api/cultures/rapports/",
        RapportCultureListAPIView.as_view(),
    ),
    path(
        "api/cultures/<int:pk>/",
        FicheCultureDetailAPIView.as_view(),
    ),

    # API réservée à DAMS Distribution — authentification par clé API
    # (X-Api-Key), seul module du repo acceptant POST. Voir
    # engagements/APP_ENGAGEMENTS.md.
    path(
        "api/engagements/",
        EngagementListCreateAPIView.as_view(),
    ),
    path(
        "api/engagements/dashboard/",
        EngagementDashboardAPIView.as_view(),
    ),
    path(
        "api/engagements/<int:pk>/",
        EngagementDetailAPIView.as_view(),
    ),
    path(
        "api/engagements/<int:pk>/remboursements/",
        RemboursementListCreateAPIView.as_view(),
    ),

    # API réservée à `dams` — lecture seule des cessions déclarées vers
    # DAMS Distribution. Voir cessions/APP_CESSIONS.md.
    path(
        "api/cessions/",
        CessionListAPIView.as_view(),
    ),
    path(
        "api/cessions/dashboard/",
        CessionDashboardAPIView.as_view(),
    ),
    path(
        "api/cessions/<int:pk>/",
        CessionDetailAPIView.as_view(),
    ),
]
