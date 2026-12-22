from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from dams_champs.api_filtres import PARAMETRES_PERIODE, DateFilterMixin
from finance.models import Categorie, Operation
from finance.serializers import (
    CategorieSerializer,
    OperationDetailSerializer,
    OperationSerializer,
)
from finance.services import totaux


class DashboardAPIView(DateFilterMixin,APIView):
    """
    Indicateurs du champ pour `dams` : simples sommes des opérations non
    annulées. L'ajustement du solde (`ParametreFinancier`, admin Django) est
    interne au champ et n'est jamais exposé ici (décision du 21/12/2026) :
    `solde` vaut revenus moins dépenses.
    """

    @extend_schema(
        operation_id='tableau_de_bord', parameters=PARAMETRES_PERIODE,
        responses=inline_serializer('TableauDeBordFinance', fields={
            'revenus': serializers.FloatField(), 'depenses': serializers.FloatField(),
            'solde': serializers.FloatField(help_text="Revenus − dépenses, sans l'ajustement interne du champ."),
            'resultat': serializers.FloatField(), 'nombre_operations': serializers.IntegerField(),
        }))
    def get(self, request):

        qs = self.apply_date_filters(Operation.objects.all(), 'operation_date')
        chiffres = totaux(qs)

        return Response({
            'revenus': chiffres['revenus'],
            'depenses': chiffres['depenses'],
            'solde': chiffres['resultat'],
            'resultat': chiffres['resultat'],
            'nombre_operations':
                qs.filter(est_annulee=False).count(),
        })

class OperationListAPIView(DateFilterMixin, APIView):
    @extend_schema(
        operation_id='operations_liste', responses=OperationSerializer(many=True),
        parameters=PARAMETRES_PERIODE + [
            OpenApiParameter('type', str, enum=['revenu', 'depense']),
            OpenApiParameter('categorie', int, description="Identifiant de catégorie."),
        ])
    def get(self, request):
        queryset = Operation.objects.select_related('categorie').prefetch_related('historique').order_by('-operation_date', '-created_at')
        queryset = self.apply_date_filters(queryset, 'operation_date')
        
        op_type = request.GET.get('type')
        if op_type == 'revenu':
            queryset = queryset.filter(operation_type='revenu')
        elif op_type == 'depense':
            queryset = queryset.filter(operation_type='depense')
        categorie_id = request.GET.get(
            'categorie'
        )
        
        if categorie_id:
        
            queryset = queryset.filter(
                categorie_id=categorie_id
            )
        return Response(OperationSerializer(queryset, many=True).data)

class OperationDetailAPIView(APIView):
    @extend_schema(operation_id='operation_detail', responses=OperationDetailSerializer)
    def get( self,request, pk):

        operation = get_object_or_404(
            Operation.objects
            .select_related('categorie')
            .prefetch_related('historique'),
            pk=pk
        )

        serializer = (
            OperationDetailSerializer(
                operation
            )
        )

        return Response(
            serializer.data
        )

class CategorieListAPIView(
    APIView
):

    @extend_schema(operation_id='categories_liste', responses=CategorieSerializer(many=True))
    def get(
        self,
        request
    ):

        serializer = (
            CategorieSerializer(
                Categorie.objects.all(),
                many=True
            )
        )

        return Response(
            serializer.data
        )
