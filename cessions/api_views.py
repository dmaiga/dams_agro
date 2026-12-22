from decimal import Decimal

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from cessions.models import Cession
from cessions.serializers import CessionSerializer
from dams_champs.api_filtres import PARAMETRES_PERIODE, DateFilterMixin


class CessionListAPIView(DateFilterMixin, APIView):
    """
    GET /api/cessions/   liste des cessions déclarées vers DAMS Distribution
    (DateFilter sur `date_cession`). Lecture seule — consommateur `dams`.
    """

    @extend_schema(
        operation_id='cessions_liste', responses=CessionSerializer(many=True),
        parameters=PARAMETRES_PERIODE + [OpenApiParameter('produit', int, description="Identifiant du produit.")])
    def get(self, request):
        queryset = Cession.objects.select_related('produit').order_by(
            '-date_cession', '-created_at'
        )

        queryset = self.apply_date_filters(queryset, 'date_cession')

        produit_id = request.GET.get('produit')
        if produit_id:
            queryset = queryset.filter(produit_id=produit_id)

        return Response(CessionSerializer(queryset, many=True).data)


class CessionDashboardAPIView(DateFilterMixin, APIView):
    """
    GET /api/cessions/dashboard/   indicateurs agrégés (DateFilter sur
    `date_cession`) — même logique que finance.DashboardAPIView et
    engagements.EngagementDashboardAPIView. Sert à `dams` (analyse_champ) à
    afficher la valeur envoyée « pour information » : ce n'est pas un
    chiffre d'affaires, `dams` ne l'ajoute pas aux revenus du champ.

    Toutes les cessions de la période comptent, quel que soit le statut de
    transmission, sauf les cessions annulées (voir cessions/APP_CESSIONS.md).
    """

    @extend_schema(
        operation_id='cessions_tableau_de_bord', parameters=PARAMETRES_PERIODE,
        responses=inline_serializer('TableauDeBordCessions', fields={
            'nombre_cessions': serializers.IntegerField(), 'quantite_totale': serializers.FloatField(),
            'montant_total': serializers.FloatField(help_text="Quantité × prix de cession, pour information."),
        }))
    def get(self, request):
        queryset = Cession.objects.exclude(statut=Cession.STATUT_ANNULEE)
        queryset = self.apply_date_filters(queryset, 'date_cession')

        montant_total = Decimal('0')
        quantite_totale = Decimal('0')

        for cession in queryset:
            montant_total += cession.quantite * cession.prix_cession
            quantite_totale += cession.quantite

        return Response({
            'nombre_cessions': queryset.count(),
            'quantite_totale': quantite_totale,
            'montant_total': montant_total,
        })


class CessionDetailAPIView(APIView):
    """
    GET /api/cessions/<pk>/   détail d'une cession.
    """

    @extend_schema(operation_id='cession_detail', responses=CessionSerializer)
    def get(self, request, pk):
        cession = get_object_or_404(
            Cession.objects.select_related('produit'),
            pk=pk
        )
        return Response(CessionSerializer(cession).data)
