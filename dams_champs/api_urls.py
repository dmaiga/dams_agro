"""API de DAMS Agro, version 1 (`/api/v1/`), réservée à DAMS Distribution (clé `X-Api-Key`, dams_champs/api_cle.py).

Une version change seulement si le contrat casse (champ retiré ou renommé, type changé) : un ajout de champ ou
d'endpoint reste en v1. Le contrat est décrit par le schéma OpenAPI généré (`/api/v1/schema/`), versionné dans
docs/api/openapi.yaml et vérifié par scripts/ci_locale.py."""
from django.urls import path
from drf_spectacular.views import SpectacularAPIView

from cessions.api_views import (
    CessionDashboardAPIView,
    CessionDetailAPIView,
    CessionListAPIView,
)
from cultures.api_views import (
    BaseConnaissancesAPIView,
    FicheCultureDetailAPIView,
    FicheCultureListAPIView,
    RapportCultureListAPIView,
)
from engagements.api_views import (
    EngagementDashboardAPIView,
    EngagementDetailAPIView,
    EngagementListCreateAPIView,
    RemboursementListCreateAPIView,
)
from finance.api_views import (
    CategorieListAPIView,
    DashboardAPIView,
    OperationDetailAPIView,
    OperationListAPIView,
)
from rapports.api_views import (
    RapportDetailAPIView,
    RapportListAPIView,
    SuperviseurListAPIView,
)

app_name = 'api_v1'

urlpatterns = [
    path('schema/', SpectacularAPIView.as_view(), name='schema'),

    # Finance du champ (lecture)
    path('dashboard/', DashboardAPIView.as_view(), name='dashboard'),
    path('operations/', OperationListAPIView.as_view(), name='operations'),
    path('operations/<int:pk>/', OperationDetailAPIView.as_view(), name='operation'),
    path('categories/', CategorieListAPIView.as_view(), name='categories'),

    # Rapports des responsables techniques (lecture)
    path('rapports/', RapportListAPIView.as_view(), name='rapports'),
    path('rapports/<int:pk>/', RapportDetailAPIView.as_view(), name='rapport'),
    path('superviseurs/', SuperviseurListAPIView.as_view(), name='superviseurs'),

    # Cultures (lecture ; « rapports/ » et « connaissances/ » avant « <pk>/ »)
    path('cultures/', FicheCultureListAPIView.as_view(), name='cultures'),
    path('cultures/connaissances/', BaseConnaissancesAPIView.as_view(), name='cultures_connaissances'),
    path('cultures/rapports/', RapportCultureListAPIView.as_view(), name='cultures_rapports'),
    path('cultures/<int:pk>/', FicheCultureDetailAPIView.as_view(), name='culture'),

    # Engagements superviseur ↔ champ (lecture et écriture par DAMS Distribution)
    path('engagements/', EngagementListCreateAPIView.as_view(), name='engagements'),
    path('engagements/dashboard/', EngagementDashboardAPIView.as_view(), name='engagements_dashboard'),
    path('engagements/<int:pk>/', EngagementDetailAPIView.as_view(), name='engagement'),
    path('engagements/<int:pk>/remboursements/', RemboursementListCreateAPIView.as_view(), name='remboursements'),

    # Envois au champ → distribution (lecture)
    path('cessions/', CessionListAPIView.as_view(), name='cessions'),
    path('cessions/dashboard/', CessionDashboardAPIView.as_view(), name='cessions_dashboard'),
    path('cessions/<int:pk>/', CessionDetailAPIView.as_view(), name='cession'),
]
