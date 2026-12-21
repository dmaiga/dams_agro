"""
Opérations du champ : modification avec historique, annulation avec motif, totaux.

Une opération se corrige en la modifiant (quantité, prix, montant, date, libellé, catégorie, note) ; chaque
modification est tracée dans `HistoriqueOperation` (qui, quand, avant, après, motif). Une opération fausse s'annule
avec un motif : elle reste visible et ne compte plus. Les totaux sont de simples sommes des opérations non annulées.
Décision du 21/12/2026 (docs/JOURNAL_DECISIONS.md).
"""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from finance.models import HistoriqueOperation, Operation

ZERO = Decimal('0')
TYPES_DEPENSE = ('depense', 'stock')

# Champs suivis par l'historique, avec leur libellé.
CHAMPS_SUIVIS = (
    ('operation_type', 'type'),
    ('categorie', 'catégorie'),
    ('label', 'libellé'),
    ('quantity', 'quantité'),
    ('unit_price', 'prix unitaire'),
    ('amount', 'montant'),
    ('operation_date', 'date'),
    ('note', 'note'),
)


def _valeur(operation, champ):
    valeur = getattr(operation, champ)
    if valeur is None or valeur == '':
        return None
    if champ == 'categorie':
        return valeur.nom
    if champ == 'operation_date':
        return valeur.strftime('%d/%m/%Y')
    if isinstance(valeur, Decimal):
        return f"{valeur:.2f}"
    return str(valeur)


def etat(operation):
    return {libelle: _valeur(operation, champ) for champ, libelle in CHAMPS_SUIVIS}


def _verifier_modifiable(operation):
    if operation.est_generee:
        raise ValidationError("Cette opération vient d'un engagement : elle se gère depuis l'engagement.")
    if operation.est_annulee:
        raise ValidationError("Cette opération est annulée : elle ne se modifie plus.")


def modifier_operation(*, operation, form, utilisateur, motif=''):
    """Enregistre le formulaire de modification et trace l'avant et l'après (seulement ce qui a changé).
    Retourne True si quelque chose a changé."""
    _verifier_modifiable(operation)
    with transaction.atomic():
        ancienne = Operation.objects.select_for_update().select_related('categorie').get(pk=operation.pk)
        avant = etat(ancienne)
        nouvelle = form.save()
        apres = etat(nouvelle)
        changes = [cle for cle in apres if avant.get(cle) != apres.get(cle)]
        if not changes:
            return False
        HistoriqueOperation.objects.create(
            operation=nouvelle, action=HistoriqueOperation.MODIFICATION, utilisateur=utilisateur,
            avant={cle: avant[cle] for cle in changes}, apres={cle: apres[cle] for cle in changes},
            motif=motif.strip(), date_action=timezone.now())
    return True


def annuler_operation(*, operation, utilisateur, motif):
    """Annule l'opération : elle reste visible, ne compte plus. Le motif est obligatoire."""
    motif = (motif or '').strip()
    if not motif:
        raise ValidationError("Indiquez pourquoi cette opération est annulée.")
    _verifier_modifiable(operation)
    with transaction.atomic():
        operation = Operation.objects.select_for_update().get(pk=operation.pk)
        operation.est_annulee = True
        operation.annulee_le = timezone.now()
        operation.motif_annulation = motif
        operation.save(update_fields=['est_annulee', 'annulee_le', 'motif_annulation'])
        HistoriqueOperation.objects.create(
            operation=operation, action=HistoriqueOperation.ANNULATION, utilisateur=utilisateur,
            avant={'état': 'active'}, apres={'état': 'annulée'}, motif=motif, date_action=operation.annulee_le)
    return operation


def totaux(queryset):
    """Revenus, dépenses et résultat d'un ensemble d'opérations : simples sommes, annulées exclues."""
    actives = queryset.filter(est_annulee=False)
    revenus = actives.filter(operation_type='revenu').aggregate(t=Sum('amount'))['t'] or ZERO
    depenses = actives.filter(operation_type__in=TYPES_DEPENSE).aggregate(t=Sum('amount'))['t'] or ZERO
    return {'revenus': revenus, 'depenses': depenses, 'resultat': revenus - depenses}
