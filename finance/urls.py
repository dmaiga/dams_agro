from django.urls import path
from finance.views import *
from finance import views_depenses, views_ventes



urlpatterns = [

    path('', operation_list, name='operation_list' ),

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

    path(
        'operations/create/',
        operation_entry,
        name='operation_entry'
    ),

    path(
        'operations/revenu/create/',
        revenue_create,
        name='revenue_create'
    ),

    path(
        'operations/depense/create/',
        expense_create,
        name='expense_create'
    ),

    path(
        'operations/stock/create/',
        stock_create,
        name='stock_create'
    ),
    path('<int:pk>/',operation_detail,name='operation_detail' ),

    path('<int:pk>/modifier/', operation_update, name='operation_update'),

    path('<int:pk>/annuler/', operation_annuler, name='operation_annuler'),

    path('categories/', category_list, name='category_list' ),

    path(
        'produits/',
        product_list,
        name='product_list'
    ),

    path(
        'produits/<int:pk>/',
        product_detail,
        name='product_detail'
    ),

    path(
        'produits/<int:pk>/update/',
        product_update,
        name='product_update'
    ),
    path(
    'produits/<int:produit_id>/production/ajouter/',
    production_create,
    name='production_create'
    ),
    
    path(
        'production/<int:pk>/modifier/',
        production_update,
        name='production_update'
    ),
]
