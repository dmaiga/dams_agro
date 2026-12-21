"""Fin des opérations de correction (décision du 21/12/2026).

1. Chaque correction est reportée dans son opération d'origine et inscrite à son historique, puis supprimée.
   Le montant corrigé devient le montant de l'opération. Si montant ÷ quantité donne un prix exact (au centime),
   ce prix remplace le prix unitaire ; sinon la quantité est gardée, le prix unitaire est effacé (inconnu) et le
   montant reste saisi tel quel.
2. Les transports des produits pour aller les vendre, saisis en revenus, deviennent des dépenses (catégorie
   « Fonctionnement », comme les autres transports).
"""
from decimal import Decimal

from django.db import migrations
from django.utils import timezone

CENTIME = Decimal('0.01')
TRANSPORTS_EN_REVENU = (96, 114)


def _texte(valeur):
    return None if valeur is None else str(valeur)


def _etat(op):
    return {'montant': _texte(op.amount), 'quantité': _texte(op.quantity), 'prix unitaire': _texte(op.unit_price),
            'type': op.operation_type}


def reporter(apps, schema_editor):
    Operation = apps.get_model('finance', 'Operation')
    Categorie = apps.get_model('finance', 'Categorie')
    Historique = apps.get_model('finance', 'HistoriqueOperation')

    originaux = Operation.objects.filter(corrects_operation__isnull=True, corrections__isnull=False).distinct()
    for op in originaux:
        for correction in Operation.objects.filter(corrects_operation=op).order_by('created_at', 'id'):
            avant = _etat(op)
            montant = correction.amount
            prix = (montant / op.quantity).quantize(CENTIME) if op.quantity else None
            if prix is not None and prix * op.quantity == montant:
                op.unit_price, op.is_manual_amount = prix, False
                motif_prix = ''
            else:
                op.unit_price, op.is_manual_amount = None, True
                motif_prix = ' Prix unitaire inconnu : montant corrigé gardé.'
            op.amount = montant
            Operation.objects.filter(pk=op.pk).update(
                amount=op.amount, unit_price=op.unit_price, is_manual_amount=op.is_manual_amount)
            Historique.objects.create(
                operation=op, action='modification', avant=avant, apres=_etat(op),
                motif=' '.join(morceau for morceau in (
                    f"Ancienne correction du {correction.created_at:%d/%m/%Y}.",
                    (correction.note.strip().rstrip('.') + '.') if correction.note.strip() else '',
                    motif_prix.strip()) if morceau),
                date_action=correction.created_at)
        Operation.objects.filter(corrects_operation=op).delete()

    fonctionnement = Categorie.objects.filter(nom='Fonctionnement').first()
    for op in Operation.objects.filter(pk__in=TRANSPORTS_EN_REVENU, operation_type='revenu',
                                       label__icontains='transport'):
        avant = _etat(op)
        op.operation_type = 'depense'
        Operation.objects.filter(pk=op.pk).update(operation_type='depense', categorie=fonctionnement)
        Historique.objects.create(
            operation=op, action='modification', avant=avant, apres=_etat(op),
            motif="Transport des produits pour aller les vendre : dépense du champ, saisie par erreur en revenu "
                  "(décision du 21/12/2026).",
            date_action=timezone.now())


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0011_historique_et_annulation'),
    ]

    operations = [
        migrations.RunPython(reporter, migrations.RunPython.noop),
    ]
