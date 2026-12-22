from django.conf import settings
from django.utils import timezone

import requests

from cessions.models import Cession, ProduitAgricole

DELAI_SECONDES = 10


def produit_par_nom(nom, unite='unité'):
    """Produit du champ de ce nom (majuscules et espaces ignorés), créé s'il n'existe pas encore.

    Liste unique des produits : sert à l'envoi et à la vente. `unite` ne sert qu'à la création."""
    nom = ProduitAgricole.normaliser_nom(nom)
    existant = ProduitAgricole.objects.filter(nom=nom).first()
    return existant or ProduitAgricole.objects.create(nom=nom, unite=unite)


def construire_payload(cession):
    """
    Payload envoyé à DAMS Distribution pour une cession (contrat : `dams`,
    docs/api/API_CESSIONS.md). `produit_id` est la clé de la correspondance
    « Produits du champ » tenue par `dams` : le produit est relié une fois,
    au premier envoi ; `unite` ne sert qu'à créer le produit côté `dams`
    s'il ne le connaît pas encore.
    """
    return {
        'idempotency_key': str(cession.idempotency_key),
        'produit': cession.produit.nom,
        'produit_id': cession.produit_id,
        'unite': cession.produit.unite,
        'quantite': str(cession.quantite),
        'prix_cession': str(cession.prix_cession),
        'date_cession': cession.date_cession.isoformat(),
    }


def _entetes():
    return {'X-Api-Key': settings.DAMS_DISTRIBUTION_OUTBOUND_API_KEY}


def message_erreur(exc):
    """Texte lisible par un utilisateur pour une erreur d'appel à DAMS Distribution."""
    if isinstance(exc, requests.Timeout):
        return "DAMS Distribution n'a pas répondu à temps. Réessayez plus tard."
    if isinstance(exc, requests.ConnectionError):
        return "DAMS Distribution est injoignable (réseau ou serveur arrêté). Réessayez plus tard."
    reponse = getattr(exc, 'response', None)
    if reponse is not None:
        try:
            detail = reponse.json().get('detail')
        except ValueError:
            detail = None
        if reponse.status_code == 403:
            return "DAMS Distribution refuse la clé d'accès : vérifier la configuration."
        if detail:
            return f"Refusé par DAMS Distribution : {detail}"
        return f"DAMS Distribution a répondu par une erreur ({reponse.status_code})."
    return "Erreur inattendue lors de l'appel à DAMS Distribution."


def _noter_echec(cession, message):
    cession.statut = Cession.STATUT_ECHEC
    cession.derniere_erreur = message
    cession.save(update_fields=['statut', 'derniere_erreur'])


def transmettre_cession(cession):
    """
    Transmet une cession à DAMS Distribution (POST). La cession locale est
    toujours acquise avant cet appel : un échec ne fait que la marquer
    « échec », avec un message lisible ; elle se renvoie ensuite sans risque
    de doublon (clé d'idempotence).

    Retourne True si la transmission a réussi, False sinon.
    """
    url = settings.DAMS_DISTRIBUTION_CESSIONS_URL

    if not url:
        _noter_echec(cession, "Adresse de DAMS Distribution non configurée (DAMS_DISTRIBUTION_CESSIONS_URL).")
        return False

    try:
        response = requests.post(
            url,
            json=construire_payload(cession),
            headers=_entetes(),
            timeout=DELAI_SECONDES,
        )
        response.raise_for_status()

    except requests.RequestException as exc:
        _noter_echec(cession, message_erreur(exc))
        return False

    cession.statut = Cession.STATUT_TRANSMISE
    cession.transmise_le = timezone.now()
    cession.derniere_erreur = ''
    cession.save(update_fields=['statut', 'transmise_le', 'derniere_erreur'])
    return True


def url_annulation(cession):
    base = settings.DAMS_DISTRIBUTION_CESSIONS_URL.rstrip('/')
    return f"{base}/{cession.idempotency_key}/annuler/"


def _marquer_annulee(cession):
    cession.statut = Cession.STATUT_ANNULEE
    cession.annulee_le = timezone.now()
    cession.derniere_erreur = ''
    cession.save(update_fields=['statut', 'annulee_le', 'derniere_erreur'])


def annuler_cession(cession):
    """
    Annule une cession. DAMS Distribution retire le lot s'il est intact, ne
    fait rien s'il n'a jamais reçu la cession, et refuse si le lot a déjà
    servi (la distribution corrige alors la quantité reçue). Une cession en
    échec est aussi annoncée à DAMS Distribution : l'échec a pu survenir
    après la création du lot.

    Retourne (True, message) si la cession est annulée, (False, message) sinon.
    """
    if cession.est_annulee:
        return True, "Cet envoi était déjà annulé."

    if not settings.DAMS_DISTRIBUTION_CESSIONS_URL:
        if cession.statut == Cession.STATUT_TRANSMISE:
            return False, (
                "Adresse de DAMS Distribution non configurée : impossible "
                "d'annuler un envoi déjà transmis."
            )
        _marquer_annulee(cession)
        return True, "Envoi annulé."

    try:
        response = requests.post(url_annulation(cession), headers=_entetes(), timeout=DELAI_SECONDES)
        response.raise_for_status()
    except requests.RequestException as exc:
        return False, message_erreur(exc)

    _marquer_annulee(cession)
    if response.json().get('status') == 'lot_retire':
        return True, "Envoi annulé : le lot a été retiré chez DAMS Distribution."
    return True, "Envoi annulé."
