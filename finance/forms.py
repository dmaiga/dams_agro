
from django import forms
from finance.models import Operation,Categorie,Produit,ProductionAgent
from django.db.models import Q

from cessions.services import produit_par_nom
from users.models import Agent

# Catégories proposées pour une dépense : celles de la production (décision du 21/12/2026).
USAGES_DEPENSE = ('depense', 'both')

class BaseOperationForm(forms.ModelForm):
    """
    Champs communs d'une opération. Le même formulaire sert à la saisie et à
    la modification (une opération se corrige en la modifiant, avec un
    historique : voir finance/services.py) ; `motif` n'est lu qu'en
    modification.
    """

    motif = forms.CharField(
        required=False,
        label="Pourquoi cette modification ?",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'ex. erreur de prix',
        }),
    )

    class Meta:

        model = Operation

        fields = [
            'categorie',
            'label',
            'quantity',
            'unit_price',
            'operation_date',
            'note',
        ]

        labels = {
            'categorie': 'Catégorie',
            'label': 'Libellé',
            'quantity': 'Quantité',
            'unit_price': 'Prix unitaire',
            'amount': 'Montant',
            'operation_date': 'Date',
            'note': 'Note',
        }

        widgets = {

            'categorie': forms.Select(
                attrs={
                    'class': 'form-select',
                }
            ),

            'label': forms.TextInput(
                attrs={
                    'class': 'form-control',
                }
            ),

            'quantity': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'inputmode': 'decimal',
                }
            ),

            'unit_price': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'inputmode': 'decimal',
                }
            ),

            'amount': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'inputmode': 'decimal',
                }
            ),

            'operation_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                },
                format='%Y-%m-%d',
            ),

            'note': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                }
            ),
        }

    TYPE = None

    def _positif(self, champ, libelle):
        valeur = self.cleaned_data.get(champ)
        if valeur is not None and valeur <= 0:
            self.add_error(champ, f"{libelle} doit être supérieur à zéro.")

    def clean(self):
        cleaned_data = super().clean()
        self._positif('quantity', 'La quantité')
        self._positif('unit_price', 'Le prix unitaire')
        return cleaned_data

    def save(self, commit=True):

        instance = super().save(
            commit=False
        )

        instance.operation_type = self.TYPE

        if commit:
            instance.save()

        return instance


class VenteForm(BaseOperationForm):
    """Une vente sur un écran (décision du 21/12/2026) : produit, prix unitaire, quantité, date, commentaire.

    Le produit se choisit dans la liste unique du champ (`cessions.ProduitAgricole`, la même que pour les envois) ;
    s'il n'y est pas, on tape son nom et il est ajouté à la liste. Le montant vaut quantité × prix unitaire ; le
    libellé est « Vente : <produit> », donné à la saisie et quand le produit change. Pas d'unité affichée, pas de
    contrôle de stock (décisions du 21/12/2026)."""

    TYPE = 'revenu'

    nouveau_produit = forms.CharField(
        required=False,
        max_length=150,
        label="Ou nouveau produit",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ex. piment', 'autocomplete': 'off',
                                      'data-nouveau-produit': ''}),
    )

    class Meta(BaseOperationForm.Meta):
        fields = ['produit_vendu', 'quantity', 'unit_price', 'operation_date', 'note']
        labels = {
            **BaseOperationForm.Meta.labels,
            'produit_vendu': 'Produit',
            'unit_price': 'Prix unitaire (F)',
            'operation_date': 'Date de la vente',
            'note': 'Commentaire (facultatif)',
        }
        widgets = {
            **BaseOperationForm.Meta.widgets,
            'produit_vendu': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01',
                                                 'inputmode': 'decimal'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01',
                                                   'inputmode': 'decimal'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['produit_vendu'].required = False
        self.fields['produit_vendu'].empty_label = 'Choisir un produit'
        self.fields['operation_date'].required = True

    def clean(self):
        cleaned_data = super().clean()
        produit = cleaned_data.get('produit_vendu')
        nom = ' '.join((cleaned_data.get('nouveau_produit') or '').split())
        cleaned_data['nouveau_produit'] = nom
        if produit and nom:
            raise forms.ValidationError(
                "Choisissez un produit de la liste ou tapez un nouveau produit, pas les deux.")
        if not produit and not nom:
            self.add_error('produit_vendu', "Choisissez un produit ou tapez le nom d'un nouveau produit.")
        if cleaned_data.get('quantity') is None and 'quantity' not in self.errors:
            self.add_error('quantity', 'La quantité est obligatoire.')
        if cleaned_data.get('unit_price') is None and 'unit_price' not in self.errors and not self.prix_inconnu:
            self.add_error('unit_price', 'Le prix unitaire est obligatoire.')
        return cleaned_data

    @property
    def prix_inconnu(self):
        """Vente reprise au montant seul (prix unitaire inconnu, décision du 21/12/2026) : sa correction garde le
        montant tant qu'aucun prix n'est donné."""
        return bool(self.instance.pk and self.instance.is_manual_amount and self.instance.unit_price is None)

    def save(self, commit=True):
        nom = self.cleaned_data.get('nouveau_produit')
        if nom:
            self.instance.produit_vendu = produit_par_nom(nom)
        if not self.instance.label or 'produit_vendu' in self.changed_data or nom:
            self.instance.label = f"Vente : {self.instance.produit_vendu.nom_affiche}"
        self.instance.is_manual_amount = self.instance.unit_price is None
        return super().save(commit=commit)


class ExpenseForm(BaseOperationForm):
    """
    Une dépense se saisit par son montant (décision du 21/12/2026). Quantité
    et prix unitaire sont facultatifs : s'ils sont tous deux donnés, le
    montant vaut leur produit.
    """

    TYPE = 'depense'

    class Meta(BaseOperationForm.Meta):
        fields = BaseOperationForm.Meta.fields + ['amount']
        labels = {
            **BaseOperationForm.Meta.labels,
            'amount': 'Montant (F)',
            'quantity': 'Quantité (facultatif)',
            'unit_price': 'Prix unitaire (F, facultatif)',
            'operation_date': 'Date de la dépense',
            'note': 'Note (facultatif)',
        }
        widgets = {
            **BaseOperationForm.Meta.widgets,
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01',
                                               'inputmode': 'decimal'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        # Catégories de la production utilisables pour une dépense (décision du 21/12/2026).
        self.fields['categorie'].queryset = Categorie.objects.filter(usage_type__in=USAGES_DEPENSE).order_by('nom')
        self.fields['amount'].required = False
        self.fields['operation_date'].required = True

    def clean(self):

        cleaned_data = super().clean()

        quantite = cleaned_data.get('quantity')
        prix = cleaned_data.get('unit_price')
        montant = cleaned_data.get('amount')

        if not cleaned_data.get('categorie'):
            self.add_error('categorie', 'La catégorie est obligatoire.')

        if (quantite is None) != (prix is None):
            self.add_error(
                'unit_price' if prix is None else 'quantity',
                'Donnez la quantité et le prix unitaire ensemble, ou seulement le montant.'
            )
        elif quantite is None and montant is None:
            self.add_error('amount', 'Le montant est obligatoire.')
        elif quantite is None and montant is not None and montant <= 0:
            self.add_error('amount', 'Le montant doit être supérieur à zéro.')

        return cleaned_data

    def save(self, commit=True):
        # Quantité et prix donnés : montant calculé ; sinon le montant saisi.
        self.instance.is_manual_amount = self.cleaned_data.get('quantity') is None
        return super().save(commit=commit)


class StockForm(BaseOperationForm):
    """Achat de stock : compté en dépense, crée le produit suivi (finance.Produit) à la première saisie."""

    TYPE = 'stock'

    def clean(self):

        cleaned_data = super().clean()

        if cleaned_data.get('quantity') is None:
            self.add_error('quantity', 'La quantité est obligatoire.')

        if cleaned_data.get('unit_price') is None:
            self.add_error('unit_price', 'Le prix unitaire est obligatoire.')

        return cleaned_data

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['categorie'].queryset = Categorie.objects.filter(
            Q(usage_type='stock')
            |
            Q(usage_type='both')
        )

    def save(self, commit=True):

        creation = self.instance.pk is None
        self.instance.is_manual_amount = False
        instance = super().save(commit=commit)

        if commit and creation:
            Produit.objects.create(
                nom=instance.label,
                operation_stock=instance,
            )

        return instance


class CategorieForm(forms.ModelForm):
    """Nouvelle catégorie de dépense (menu « Plus », Catégories). Un nom déjà pris, majuscules ignorées, est
    refusé."""

    class Meta:
        model = Categorie
        fields = ['nom']
        labels = {'nom': 'Nom de la nouvelle catégorie'}
        widgets = {'nom': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'off',
                                                 'placeholder': 'ex. Semences'})}

    def clean_nom(self):
        nom = ' '.join(self.cleaned_data['nom'].split())
        if Categorie.objects.filter(nom__iexact=nom).exists():
            raise forms.ValidationError("Cette catégorie existe déjà.")
        return nom[:1].upper() + nom[1:]

    def save(self, commit=True):
        self.instance.usage_type = 'depense'
        return super().save(commit=commit)


FORMULAIRES_PAR_TYPE = {
    'revenu': VenteForm,
    'depense': ExpenseForm,
    'stock': StockForm,
}


class ProduitForm(forms.ModelForm):

    class Meta:

        model = Produit

        fields = [
            'quantite_initiale',
            'quantite_vendue',
            'quantite_perdue',
            'quantite_offerte',
            'note',
        ]

        widgets = {

            'quantite_initiale': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': '0'
                }
            ),

            'quantite_vendue': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': '0'
                }
            ),

            'quantite_perdue': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': '0'
                }
            ),

            'quantite_offerte': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': '0'
                }
            ),

            'note': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 4,
                }
            ),
        }
        
    def clean(self):

        cleaned_data = super().clean()

        initiale = (
            cleaned_data.get(
                'quantite_initiale'
            ) or 0
        )

        vendue = (
            cleaned_data.get(
                'quantite_vendue'
            ) or 0
        )

        perdue = (
            cleaned_data.get(
                'quantite_perdue'
            ) or 0
        )

        offerte = (
            cleaned_data.get(
                'quantite_offerte'
            ) or 0
        )

        total = (
            vendue
            + perdue
            + offerte
        )

        if total > initiale:

            raise forms.ValidationError(
                (
                    'Le total vendu, perdu et offert '
                    'dépasse la quantité initiale.'
                )
            )

        return cleaned_data

class ProductionAgentForm(forms.ModelForm):

    class Meta:
        model = ProductionAgent
        fields = [
            'agent',
            'quantite_attachee'
        ]
        widgets = {
            'agent': forms.Select(
                attrs={
                    'class': 'form-select'
                }
            ),
            'quantite_attachee': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'min': 0
                }
            ),
        }

    def __init__(
        self,
        *args,
        superviseur=None,
        **kwargs
    ):

        super().__init__(*args, **kwargs)

        if superviseur:

            self.fields['agent'].queryset = (
                Agent.objects.filter(
                    superviseur=superviseur,
                    actif=True
                )
            )