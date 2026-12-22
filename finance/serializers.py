from decimal import Decimal, InvalidOperation

from rest_framework import serializers

from finance.models import (
    Categorie,
    HistoriqueOperation,
    Operation,
)

# =========================
# CATEGORIES
# =========================

class CategorieSerializer(serializers.ModelSerializer):
    """
    Sérialiseur de base pour le modèle Categorie.
    Convertit directement les champs du modèle en JSON.
    """
    class Meta:
        model = Categorie
        fields = ['id', 'nom', 'usage_type']

# =========================
# OPERATIONS
# =========================
# Contrat lu par `dams` (analyse_champ) : une opération a un seul montant ;
# elle se corrige en la modifiant (historique) et s'annule avec un motif.
# Décision du 21/12/2026.

class HistoriqueOperationSerializer(serializers.ModelSerializer):

    action_display = serializers.CharField(source='get_action_display', read_only=True)

    class Meta:
        model = HistoriqueOperation
        fields = ['action', 'action_display', 'date_action', 'avant', 'apres', 'motif']


class OperationSerializer(serializers.ModelSerializer):
    categorie_nom = serializers.CharField(
        source='categorie.nom',
        read_only=True,
        default='-'
    )
    montant = serializers.DecimalField(
        source='amount',
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    est_modifiee = serializers.SerializerMethodField()
    montant_initial = serializers.SerializerMethodField()

    class Meta:
        model = Operation
        fields = [
            'id',
            'operation_type',
            'categorie',
            'categorie_nom',
            'label',
            'quantity',
            'montant',
            'est_modifiee',
            'montant_initial',
            'est_annulee',
            'operation_date',
        ]

    def get_est_modifiee(self, obj) -> bool:
        return any(h.action == HistoriqueOperation.MODIFICATION for h in obj.historique.all())

    def get_montant_initial(self, obj) -> str | None:
        """Montant avant la première modification du montant, s'il diffère du montant actuel ; sinon null.
        `dams` montre l'ancien et le nouveau dans sa liste sans lire le détail de chaque opération. Lu sur
        l'historique déjà chargé avec la liste (le plus récent d'abord) : aucune requête de plus."""
        avants = [h.avant['montant'] for h in obj.historique.all()
                  if h.action == HistoriqueOperation.MODIFICATION and (h.avant or {}).get('montant') is not None]
        if not avants:
            return None
        try:
            return None if Decimal(str(avants[-1])) == obj.amount else str(avants[-1])
        except InvalidOperation:
            return None


class OperationDetailSerializer(OperationSerializer):

    categorie_nom = serializers.CharField(
        source='categorie.nom',
        read_only=True,
        default='Non catégorisé'
    )

    historique = HistoriqueOperationSerializer(
        many=True,
        read_only=True
    )

    class Meta(OperationSerializer.Meta):
        fields = OperationSerializer.Meta.fields + [
            'unit_price',
            'note',
            'annulee_le',
            'motif_annulation',
            'created_at',
            'historique',
        ]
