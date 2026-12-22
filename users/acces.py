"""Contrôle d'accès par rôle des pages du responsable technique (rapports, agents)."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def technique_requise(vue):
    """Page du responsable technique : compte `superviseur` connecté ; tout autre compte est refusé (403), même par
    l'URL. Les données restent ensuite filtrées sur le compte connecté (ses agents, ses rapports)."""

    @login_required
    @wraps(vue)
    def enveloppe(request, *args, **kwargs):
        if not request.user.est_superviseur:
            raise PermissionDenied
        return vue(request, *args, **kwargs)

    return enveloppe
