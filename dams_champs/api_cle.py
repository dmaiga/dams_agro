"""Accès à l'API (/api/) : réservée à DAMS Distribution, par la clé partagée `DAMS_DISTRIBUTION_API_KEY`.

Règle par défaut de toute l'API (REST_FRAMEWORK, settings.py) : lectures (tableau de bord, opérations, catégories,
rapports, cultures, envois) comme écritures (engagements). Pas de session : un navigateur connecté n'y a pas accès
non plus. La même clé est envoyée par `dams` (analyse_champ/services.py) dans l'en-tête X-Api-Key."""
import hmac

from django.conf import settings
from rest_framework.permissions import BasePermission


class HasDamsDistributionAPIKey(BasePermission):
    """Autorise seulement une requête portant la clé de DAMS Distribution dans l'en-tête X-Api-Key (comparaison à
    temps constant). Sans clé configurée, tout est refusé."""

    message = "Clé API absente ou invalide."

    def has_permission(self, request, view):
        expected = getattr(settings, 'DAMS_DISTRIBUTION_API_KEY', '')
        provided = request.headers.get('X-Api-Key', '')
        if not expected or not provided:
            return False
        return hmac.compare_digest(provided, expected)
