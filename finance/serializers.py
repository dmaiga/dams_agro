from rest_framework import serializers

from finance.models import (
    Categorie,
    HistoriqueOperation,
    Operation,
    Produit,
    ProductionAgent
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
            'est_annulee',
            'operation_date',
        ]

    def get_est_modifiee(self, obj):
        return any(h.action == HistoriqueOperation.MODIFICATION for h in obj.historique.all())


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


# =========================
# AGENTS
# =========================

class ProductionAgentSerializer(serializers.ModelSerializer):
    """
    Sérialiseur pour les agents de production.
    Ajoute un champ calculé 'agent_nom' pour formater le nom complet de l'agent.
    """
    agent_nom = serializers.SerializerMethodField()
    
    class Meta:
        model = ProductionAgent
        fields = ['id', 'agent', 'agent_nom', 'quantite_attachee', 'created_at']

    def get_agent_nom(self, obj):
        # Concaténation du prénom et nom de l'agent lié
        return f"{obj.agent.prenom} {obj.agent.nom}"

class AgentPerformanceSerializer(
    serializers.Serializer
):

    agent_id = serializers.IntegerField()

    agent_nom = serializers.CharField()

    nombre_interventions = (
        serializers.IntegerField()
    )

    quantite_totale = (
        serializers.IntegerField()
    )
    
# =========================
# PRODUITS
# =========================

class ProduitSerializer(serializers.ModelSerializer):
    """
    Sérialiseur principal pour les Produits.
    - Aggregue des données provenant d'un modèle lié (operation_stock).
    - Affiche des champs ReadOnlyField qui sont supposés être calculés au niveau du modèle.
    - Imbrique le ProductionAgentSerializer pour montrer les contributions par agent.
    """
    categorie_nom = serializers.CharField(source='operation_stock.categorie.nom', read_only=True)
    operation_date = serializers.DateField(source='operation_stock.operation_date', read_only=True)
    montant_achat = serializers.ReadOnlyField(source='operation_stock.amount')
    
    stock_restant = serializers.ReadOnlyField()
    quantite_attachee_totale = serializers.ReadOnlyField()
    
    production_est_equilibree = serializers.ReadOnlyField()
    quantite_theorique=serializers.SerializerMethodField()
    # Liste imbriquée des contributions des agents à ce produit
    contributions = ProductionAgentSerializer(many=True, read_only=True)

    class Meta:
        model = Produit
        fields = [
            'id', 'nom', 'categorie_nom', 'operation_date', 'montant_achat', 
            'quantite_initiale', 'quantite_vendue', 'quantite_offerte', 
            'quantite_perdue', 'stock_restant', 'quantite_attachee_totale', 
            'quantite_theorique', 'production_est_equilibree', 'note', 
            'created_at', 'contributions',
        ]
    def get_quantite_theorique(self,obj):
        return obj.quantite_vendue + obj.quantite_offerte