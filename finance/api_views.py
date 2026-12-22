from datetime import timedelta
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response

from finance.models import Categorie, Operation
from finance.services import totaux
from finance.serializers import CategorieSerializer, OperationDetailSerializer, OperationSerializer

class DateFilterMixin:
    """
    Mixin pour centraliser la logique de filtrage par dates.
    """
    def apply_period_filter(self, queryset, field_name):
        period = self.request.GET.get('period')
        today = timezone.now().date()
        
        filters = {
            'today': today,
            'week': today - timedelta(days=7),
            'month': today - timedelta(days=30),
            'year': today - timedelta(days=365)
        }
        
        if period in filters:
            if period == 'today':
                return queryset.filter(**{field_name: today})
            return queryset.filter(**{f'{field_name}__gte': filters[period]})
        return queryset

    def apply_custom_date_filter(self, queryset, field_name):
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        
        if date_from:
            queryset = queryset.filter(**{f'{field_name}__gte': date_from})
        if date_to:
            queryset = queryset.filter(**{f'{field_name}__lte': date_to})
        return queryset

    def apply_date_filters(self, queryset, field_name):
        queryset = self.apply_period_filter(queryset, field_name)
        queryset = self.apply_custom_date_filter(queryset, field_name)
        return queryset

    
class DashboardAPIView(DateFilterMixin,APIView):
    """
    Indicateurs du champ pour `dams` : simples sommes des opérations non
    annulées. L'ajustement du solde (`ParametreFinancier`, admin Django) est
    interne au champ et n'est jamais exposé ici (décision du 21/12/2026) :
    `solde` vaut revenus moins dépenses.
    """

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
