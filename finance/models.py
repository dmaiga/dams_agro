from decimal import Decimal

from django.db import models

from django.conf import settings

from users.models import Agent

class Categorie(models.Model):

    TYPE_CHOICES = (
        ('depense', 'Dépense'),
        ('revenu', 'Revenu'),
        ('stock', 'Stock'),
        ('both', 'Les deux'),
    )

    nom = models.CharField(
        max_length=100,
        unique=True
    )

    usage_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default='both'
    )

    description = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = 'Catégorie'
        verbose_name_plural = 'Catégories'

    def __str__(self):
        return self.nom
    
class ParametreFinancier(models.Model):
    """
    Paramètres financiers globaux (modèle singleton).

    Permet au responsable financier / superuser d'ajuster manuellement
    le solde via l'admin. Quand `solde_ajuster` est renseigné, c'est cette
    valeur qui est exposée au lieu du calcul naïf (revenus - dépenses).
    """

    solde_ajuster = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0"),
        verbose_name="Ajustement du solde",
        help_text=(
            "Montant (+/-) ajouté au solde calculé. "
            "Solde exposé = revenus - dépenses + ajustement."
        )
    )

    note = models.TextField(
        blank=True,
        help_text="Raison / justification de l'ajustement."
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        verbose_name = "Paramètre financier"
        verbose_name_plural = "Paramètres financiers"

    def __str__(self):
        return "Paramètres financiers"

    def save(self, *args, **kwargs):
        # Force le singleton : toujours pk=1
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Operation(models.Model):
    TYPE_CHOICES = (
        ('', 'Sélectionner un type'),
        ('revenu', 'Revenu'),
        ('depense', 'Dépense'),
        ('stock', 'Stock'),

    )

    operation_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES
    )

    categorie = models.ForeignKey(
        Categorie,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='operations'
    )

    label = models.CharField(
        max_length=255
    )

    # Produit vendu (vente seulement) : liste unique des produits du champ, la même que pour les envois.
    produit_vendu = models.ForeignKey(
        'cessions.ProduitAgricole',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='ventes'
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    operation_date = models.DateField()

    note = models.TextField(
        blank=True
    )

    # Montant saisi directement (dépense sans quantité ni prix, opération
    # générée par un engagement) : sinon il vaut quantité × prix unitaire.
    is_manual_amount = models.BooleanField(
        default=False
    )

    # Une opération fausse ne se supprime pas : elle s'annule avec un motif,
    # reste visible et ne compte plus dans les totaux.
    est_annulee = models.BooleanField(
        default=False
    )

    annulee_le = models.DateTimeField(
        null=True,
        blank=True
    )

    motif_annulation = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = [
            '-operation_date',
            '-created_at'
        ]

        indexes = [

            models.Index(
                fields=['operation_type']
            ),

            models.Index(
                fields=['operation_date']
            ),

            models.Index(
                fields=['categorie']
            ),

            models.Index(
                fields=[
                    'operation_type',
                    'operation_date'
                ]
            ),
        ]

    def save(self, *args, **kwargs):

        if not self.is_manual_amount:

            quantity = self.quantity or Decimal('0')

            unit_price = self.unit_price or Decimal('0')

            self.amount = quantity * unit_price

        super().save(*args, **kwargs)

    def __str__(self):
        return self.label

    @property
    def est_generee(self):
        """Opération créée par un engagement : elle se gère depuis l'engagement, pas ici."""
        return self.engagement_origine.exists() or self.remboursement_origine.exists()


class HistoriqueOperation(models.Model):
    """
    Trace d'une modification ou d'une annulation d'opération : qui, quand,
    valeurs avant et après, motif. Une opération se corrige en la modifiant ;
    cet historique remplace les anciennes opérations de correction.
    """

    MODIFICATION = 'modification'
    ANNULATION = 'annulation'

    # Type d'opération tel qu'il s'affiche dans un changement (« revenu → dépense »).
    TYPES_LISIBLES = {'revenu': 'revenu', 'depense': 'dépense', 'stock': 'achat de stock'}

    ACTION_CHOICES = (
        (MODIFICATION, 'Modification'),
        (ANNULATION, 'Annulation'),
    )

    operation = models.ForeignKey(
        Operation,
        on_delete=models.CASCADE,
        related_name='historique'
    )

    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES
    )

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='+'
    )

    avant = models.JSONField(
        default=dict
    )

    apres = models.JSONField(
        default=dict
    )

    motif = models.TextField(
        blank=True
    )

    date_action = models.DateTimeField()

    class Meta:
        ordering = ['-date_action', '-id']
        verbose_name = "Historique d'une opération"
        verbose_name_plural = "Historique des opérations"

    def __str__(self):
        return f"{self.get_action_display()} — {self.operation}"

    @staticmethod
    def valeur_lisible(valeur):
        """« 10500.00 » devient « 10 500 », « 2.50 » devient « 2,5 » ; un texte reste tel quel ; rien : « — »."""
        if valeur in (None, ''):
            return '—'
        try:
            nombre = Decimal(str(valeur))
        except ArithmeticError:
            return str(valeur)
        if not nombre.is_finite():
            return str(valeur)
        texte = f"{nombre:,.2f}".rstrip('0').rstrip('.')
        return texte.replace(',', '\u202f').replace('.', ',')

    @property
    def changements(self):
        """(champ, avant, après) lisibles, seulement pour ce qui a changé (les anciennes lignes gardaient tout)."""
        cles = list(self.avant) + [c for c in self.apres if c not in self.avant]
        def lisible(cle, valeur):
            if cle == 'type' and valeur in self.TYPES_LISIBLES:
                return self.TYPES_LISIBLES[valeur]
            return self.valeur_lisible(valeur)

        return [(cle, lisible(cle, self.avant.get(cle)), lisible(cle, self.apres.get(cle)))
                for cle in cles if self.avant.get(cle) != self.apres.get(cle)]


class Produit(models.Model):
    nom = models.CharField(
        max_length=150
    )
    operation_stock = models.OneToOneField(
        Operation,
        on_delete=models.CASCADE,
        related_name='produit'
    )
    quantite_initiale = models.PositiveIntegerField(
        default=0
    )
    quantite_vendue = models.PositiveIntegerField(
        default=0
    )
    quantite_perdue = models.PositiveIntegerField(
        default=0
    )
    quantite_offerte = models.PositiveIntegerField(
        default=0
    )
    note = models.TextField(
        blank=True
    )    
    created_at = models.DateTimeField(
        auto_now_add=True
    )

    @property
    def stock_restant(self):

        return (
            self.quantite_initiale
            - self.quantite_vendue
            - self.quantite_perdue
        )

    @property
    def quantite_attachee_totale(self):
    
        return sum(
            contribution.quantite_attachee
            for contribution in self.contributions.all()
        )
    
    @property
    def production_est_equilibree(self):
    
        return (
            self.quantite_attachee_totale
            ==
            self.quantite_theorique
        )

    @property
    def quantite_attendue_agents(self):

        return ( 
              self.quantite_vendue
            + self.quantite_offerte    
        )

    def __str__(self):

        return self.nom
    
class ProductionAgent(models.Model):
    produit = models.ForeignKey(
        Produit,
        on_delete=models.CASCADE,
        related_name='contributions'
    )
    agent = models.ForeignKey(
        Agent,
        on_delete=models.CASCADE,
        related_name='productions'
    )
    quantite_attachee = models.PositiveIntegerField()
    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return (
            f"{self.agent} - "
            f"{self.quantite_attachee}"
        )