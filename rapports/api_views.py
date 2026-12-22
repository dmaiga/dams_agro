

from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import generics
from rest_framework.pagination import PageNumberPagination

from dams_champs.api_filtres import PARAMETRES_PERIODE, DateFilterMixin
from rapports.models import RapportJournalier
from rapports.serializers import RapportJournalierSerializer, SuperviseurSerializer
from users.models import User


class RapportPagination( PageNumberPagination):
    page_size = 20

@extend_schema_view(get=extend_schema(operation_id='rapports_liste', parameters=PARAMETRES_PERIODE + [
    OpenApiParameter('superviseur', int, description="Identifiant du responsable technique.")]))
class RapportListAPIView(DateFilterMixin, generics.ListAPIView):
    serializer_class = RapportJournalierSerializer
    pagination_class = RapportPagination
    def get_queryset(self):
        queryset = (
            RapportJournalier.objects
            .select_related("superviseur")
            .prefetch_related(
                "participants",
                "participants__agent"
            )
            .order_by("-date")
        )
        queryset = self.apply_date_filters(
            queryset,
            "date"
        )
        superviseur = self.request.GET.get(
            "superviseur"
        )
        if superviseur:
            queryset = queryset.filter(
                superviseur_id=superviseur
            )
        return queryset
    

@extend_schema_view(get=extend_schema(operation_id='rapport_detail'))
class RapportDetailAPIView( generics.RetrieveAPIView):
    serializer_class = RapportJournalierSerializer
    queryset = (
        RapportJournalier.objects
        .select_related("superviseur")
        .prefetch_related(
            "participants",
            "participants__agent"
        )
    )

@extend_schema_view(get=extend_schema(operation_id='superviseurs_liste'))
class SuperviseurListAPIView( generics.ListAPIView):

    serializer_class = ( SuperviseurSerializer)

    queryset = (
        User.objects
        .filter(
            rapports__isnull=False
        )
        .distinct()
        .order_by('last_name', 'first_name', 'id')  # ordre stable : la pagination ne saute ni ne répète personne
    )