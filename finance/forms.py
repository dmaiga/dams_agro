
from django import forms
from finance.models import Categorie, Operation

from cessions.forms import ChoixProduitMixin

# Catégories proposées pour une dépense : celles de la production (décision du 21/12/2026).
USAGES_DEPENSE = ('depense',)

class BaseOperationForm(forms.ModelForm):
    """
    Champs communs d'une opération. Le même formulaire sert à la saisie et à
    la modification (une opération se corrige en la modifiant, avec un
    historique : voir finance/services.py) ; `motif` n'est lu qu'en
    modification.
    """

    motif = forms.CharField(
        required=False,
        label="Pourquoi cette correction ?",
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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Une correction dit toujours pourquoi : le motif est gardé dans l'historique.
        if self.instance.pk:
            self.fields['motif'].required = True
            self.fields['motif'].error_messages['required'] = "Indiquez pourquoi vous corrigez."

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


class VenteForm(ChoixProduitMixin, BaseOperationForm):
    """Une vente sur un écran (décision du 21/12/2026) : produit, quantité, prix unitaire, date, commentaire.

    Produit de la liste unique du champ (`cessions.ProduitAgricole`, la même que pour les envois), dans une liste
    déroulante avec recherche, ou nouveau produit (interrupteur). Le montant vaut quantité × prix unitaire ; le
    libellé est « Vente : <produit> », donné à la saisie et quand le produit change. Pas d'unité affichée, pas de
    contrôle de stock (décisions du 21/12/2026)."""

    TYPE = 'revenu'
    CHAMP_PRODUIT = 'produit_vendu'

    class Meta(BaseOperationForm.Meta):
        fields = ['produit_vendu', 'quantity', 'unit_price', 'operation_date', 'note']
        labels = {
            **BaseOperationForm.Meta.labels,
            'produit_vendu': 'Produit',
            'unit_price': 'Prix unitaire (F)',
            'operation_date': 'Date de la vente',
            'note': 'Commentaire',
        }
        widgets = {
            **BaseOperationForm.Meta.widgets,
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01',
                                                 'inputmode': 'decimal'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01',
                                                   'inputmode': 'decimal'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._preparer_choix_produit()
        self.fields['operation_date'].required = True

    def clean(self):
        cleaned_data = self._nettoyer_choix_produit(super().clean())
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
        produit = self._produit_choisi()
        change = self.cleaned_data.get('creer_produit') or 'produit_vendu' in self.changed_data
        self.instance.produit_vendu = produit
        if not self.instance.label or change:
            self.instance.label = f"Vente : {produit.nom_affiche}"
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
            'note': 'Note',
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
        self.fields['categorie'].empty_label = 'Choisir une catégorie'
        self.fields['categorie'].widget.attrs.update({'class': 'form-select js-searchable',
                                                     'data-search-placeholder': 'Rechercher une catégorie'})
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
