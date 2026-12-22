import uuid
from decimal import Decimal

from django.db import models


class ProduitAgricole(models.Model):
    """
    Référentiel simple des produits agricoles pouvant être cédés à DAMS
    Distribution. Distinct de `finance.Produit` (qui naît d'une opération
    de stock) : pas de FK vers `finance`, pas de lien avec `culture` — ce
    n'est qu'un référentiel nom → cession, volontairement minimal.
    """

    UNITE_CHOICES = (
        ('unité', 'unité'),
        ('kg', 'kg'),
        ('sac', 'sac'),
        ('caisse', 'caisse'),
        ('botte', 'botte'),
    )

    # Toujours en minuscules, espaces nettoyés (`save`) : « Gombo », « GOMBO » et « gombo » sont le même produit.
    # À l'écran : `nom_affiche`.
    nom = models.CharField(
        max_length=150,
        unique=True
    )

    # Unité dans laquelle le produit est compté et envoyé (« unité » par défaut : 8 unités de glace, 7 de
    # concombre). Transmise à DAMS Distribution, qui s'en sert seulement pour créer le produit la première fois
    # qu'il le reçoit.
    unite = models.CharField(
        max_length=20,
        choices=UNITE_CHOICES,
        default='unité'
    )

    note = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = 'Produit agricole'
        verbose_name_plural = 'Produits agricoles'
        ordering = ['nom']

    @staticmethod
    def normaliser_nom(nom):
        """Forme enregistrée d'un nom de produit : minuscules, espaces nettoyés."""
        return ' '.join((nom or '').split()).lower()

    def save(self, *args, **kwargs):
        self.nom = self.normaliser_nom(self.nom)
        super().save(*args, **kwargs)

    @property
    def nom_affiche(self):
        """Nom à l'écran, le même quelle que soit la saisie : « Gombo »."""
        return self.nom[:1].upper() + self.nom[1:]

    def quantite_avec_unite(self, quantite):
        """« 10 unités », « 1 unité », « 16 kg », « 3 sacs » : l'unité prend un s à partir de 2, sauf « kg »."""
        nombre = '' if quantite is None else f"{Decimal(quantite).normalize():f}".replace('.', ',')
        pluriel = self.unite != 'kg' and quantite is not None and quantite >= 2
        return f"{nombre} {self.unite}{'s' if pluriel else ''}"

    def __str__(self):
        return self.nom_affiche


class Cession(models.Model):
    """
    Cession d'un produit agricole à DAMS Distribution. Trace
    transactionnelle historique uniquement : ne crée pas de
    `finance.Operation`, n'impacte pas le solde, ne génère aucune dette
    ni mécanisme de recouvrement (voir cessions/APP_CESSIONS.md, règles métier).
    """

    STATUT_LOCALE = 'locale'
    STATUT_TRANSMISE = 'transmise'
    STATUT_ECHEC = 'echec'
    STATUT_ANNULEE = 'annulee'

    STATUT_CHOICES = (
        (STATUT_LOCALE, 'Créée localement'),
        (STATUT_TRANSMISE, 'Transmise à DAMS Distribution'),
        (STATUT_ECHEC, 'Échec de transmission'),
        (STATUT_ANNULEE, 'Annulée'),
    )

    produit = models.ForeignKey(
        ProduitAgricole,
        on_delete=models.PROTECT,
        related_name='cessions'
    )

    quantite = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    prix_cession = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Prix unitaire de cession (par unité de quantité, pas un montant total)."
    )

    date_cession = models.DateField()

    note = models.TextField(
        blank=True
    )

    # Identifiant stable et indépendant de la clé primaire Django, généré
    # à la création. Sert de clé d'idempotence lors de la transmission à
    # DAMS Distribution : renvoyer la même cession plusieurs fois ne doit
    # jamais faire créer plusieurs LotEntrepot côté DAMS.
    idempotency_key = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    # Statut de la transmission à DAMS Distribution. Volontairement minimal
    # (pas de file d'attente ni de retry automatique) : la création locale
    # de la cession reste toujours acquise, indépendamment du succès de
    # sa transmission — voir cessions/services.py.
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default=STATUT_LOCALE
    )

    transmise_le = models.DateTimeField(
        null=True,
        blank=True
    )

    derniere_erreur = models.TextField(
        blank=True,
        help_text="Message de la dernière erreur de transmission, le cas échéant."
    )

    # Une cession erronée s'annule (le lot est retiré chez DAMS Distribution
    # s'il est intact) puis se refait : jamais de modification en place.
    annulee_le = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = 'Cession'
        verbose_name_plural = 'Cessions'
        ordering = ['-date_cession', '-created_at']
        indexes = [
            models.Index(fields=['date_cession']),
            models.Index(fields=['produit']),
            # Pastille « envois en échec » du menu, calculée à chaque page du responsable financier.
            models.Index(fields=['statut'], name='cession_statut_idx'),
        ]

    def __str__(self):
        return f"Cession {self.produit} - {self.quantite}"

    @property
    def peut_etre_renvoyee(self):
        return self.statut in (self.STATUT_LOCALE, self.STATUT_ECHEC)

    @property
    def est_annulee(self):
        return self.statut == self.STATUT_ANNULEE
