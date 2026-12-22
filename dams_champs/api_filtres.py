"""Filtres de période communs à l'API (`?period=`, `?date_from=`, `?date_to=`) et leur description pour le schéma
OpenAPI : une seule définition pour toutes les apps."""
from datetime import timedelta

from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter

PARAMETRES_PERIODE = [
    OpenApiParameter('period', str, enum=['today', 'week', 'month', 'year'],
                     description="Période glissante : aujourd'hui, 7, 30 ou 365 derniers jours."),
    OpenApiParameter('date_from', OpenApiTypes.DATE, description="Date de début incluse (AAAA-MM-JJ)."),
    OpenApiParameter('date_to', OpenApiTypes.DATE, description="Date de fin incluse (AAAA-MM-JJ)."),
]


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
