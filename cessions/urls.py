from django.urls import path
from cessions.views import cession_annuler, cession_create, cession_list, cession_renvoyer


urlpatterns = [

    path('', cession_list, name='cession_list'),

    path('creer/', cession_create, name='cession_create'),

    path('<int:pk>/renvoyer/', cession_renvoyer, name='cession_renvoyer'),

    path('<int:pk>/annuler/', cession_annuler, name='cession_annuler'),
]
