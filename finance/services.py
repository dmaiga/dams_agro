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
from django.db.models import Count, Q, Sum
from django.utils import timezone

from finance.models import HistoriqueOperation, Operation

ZERO = Decimal('0')
TYPES_DEPENSE = ('depense', 'stock')

# Champs suivis par l'historique, avec leur libellé.
CHAMPS_SUIVIS = (
    ('operation_type', 'type'),
    ('categorie', 'catégorie'),
    ('produit_vendu', 'produit'),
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
    if champ == 'produit_vendu':
        return valeur.nom_affiche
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
        ancienne = (Operation.objects.select_for_update().select_related('categorie', 'produit_vendu')
                    .get(pk=operation.pk))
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


# Motif de l'historique écrit par la reprise des ventes en texte libre (migration finance 0015) : relier une vente
# à son produit n'est pas une correction.
MOTIF_REPRISE = "Reprise des ventes saisies en texte libre : produit reconnu dans le libellé."


def ventes(recherche='', mois=None):
    """Ventes du champ, de la plus récente à la plus ancienne, annulées comprises (elles restent visibles).

    Les revenus créés par un engagement (avances) ne sont pas des ventes. `recherche` porte sur le produit, le
    libellé et le commentaire ; `mois` est une date du mois voulu. `nb_modifications` compte les corrections."""
    resultat = (Operation.objects.filter(operation_type='revenu', engagement_origine__isnull=True,
                                         remboursement_origine__isnull=True)
                .select_related('produit_vendu')
                .annotate(nb_modifications=Count('historique', filter=Q(
                    historique__action=HistoriqueOperation.MODIFICATION) & ~Q(historique__motif=MOTIF_REPRISE)))
                .order_by('-operation_date', '-created_at'))
    if mois:
        resultat = resultat.filter(operation_date__year=mois.year, operation_date__month=mois.month)
    for mot in recherche.split():
        resultat = resultat.filter(Q(produit_vendu__nom__icontains=mot) | Q(label__icontains=mot)
                                   | Q(note__icontains=mot))
    return resultat


def mois_des_ventes():
    """Mois où au moins une vente a été saisie, du plus récent au plus ancien (filtre de la liste)."""
    return ventes().order_by().dates('operation_date', 'month', order='DESC')
