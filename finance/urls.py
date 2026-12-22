from django.urls import path

from finance import views, views_depenses, views_ventes

urlpatterns = [
    # Ancienne liste de toutes les opérations : mène à l'historique.
    path('', views.operation_list, name='operation_list'),

    # Ventes (interface téléphone, lot 3.2)
    path('ventes/', views_ventes.vente_list, name='vente_list'),
    path('ventes/nouvelle/', views_ventes.vente_create, name='vente_create'),
    path('ventes/<int:pk>/', views_ventes.vente_detail, name='vente_detail'),
    path('ventes/<int:pk>/corriger/', views_ventes.vente_update, name='vente_update'),
    path('ventes/<int:pk>/annuler/', views_ventes.vente_annuler, name='vente_annuler'),

    # Dépenses (interface téléphone, lot 3.3)
    path('depenses/', views_depenses.depense_list, name='depense_list'),
    path('depenses/nouvelle/', views_depenses.depense_create, name='depense_create'),
    path('depenses/<int:pk>/', views_depenses.depense_detail, name='depense_detail'),
    path('depenses/<int:pk>/corriger/', views_depenses.depense_update, name='depense_update'),
    path('depenses/<int:pk>/annuler/', views_depenses.depense_annuler, name='depense_annuler'),

    path('categories/', views.category_list, name='category_list'),
]
