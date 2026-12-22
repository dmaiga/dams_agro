from django import forms

from cessions.models import Cession, ProduitAgricole
from cessions.services import produit_par_nom


class ChoixProduitMixin(forms.Form):
    """Choix du produit (envoi, vente) : un produit de la liste unique, dans une liste déroulante avec recherche, ou,
    interrupteur « Nouveau produit » coché, un nom tapé (ajouté à la liste à l'enregistrement). L'interrupteur
    décide : jamais les deux à la fois. `CHAMP_PRODUIT` : nom du champ du modèle qui reçoit le produit."""

    CHAMP_PRODUIT = 'produit'

    creer_produit = forms.BooleanField(required=False, label="Nouveau produit")
    nouveau_produit = forms.CharField(
        required=False,
        max_length=150,
        label="Nom du nouveau produit",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ex. piment', 'autocomplete': 'off'}),
    )

    def _preparer_choix_produit(self):
        champ = self.fields[self.CHAMP_PRODUIT]
        champ.required = False
        champ.empty_label = 'Choisir un produit'
        champ.queryset = ProduitAgricole.objects.order_by('nom')
        champ.widget.attrs.update({'class': 'form-select js-searchable', 'data-search-placeholder': 'Rechercher un produit'})

    def _nettoyer_choix_produit(self, cleaned_data):
        if cleaned_data.get('creer_produit'):
            nom = ProduitAgricole.normaliser_nom(cleaned_data.get('nouveau_produit'))
            cleaned_data['nouveau_produit'] = nom
            cleaned_data[self.CHAMP_PRODUIT] = None
            if not nom:
                self.add_error('nouveau_produit', "Tapez le nom du nouveau produit.")
        else:
            cleaned_data['nouveau_produit'] = ''
            if not cleaned_data.get(self.CHAMP_PRODUIT) and self.CHAMP_PRODUIT not in self.errors:
                self.add_error(self.CHAMP_PRODUIT, "Choisissez un produit dans la liste.")
        return cleaned_data

    def _produit_choisi(self, unite='unité'):
        """Produit à enregistrer : le nouveau (créé s'il n'existe pas déjà) ou celui de la liste."""
        nom = self.cleaned_data.get('nouveau_produit')
        return produit_par_nom(nom, unite) if nom else self.cleaned_data.get(self.CHAMP_PRODUIT)


class CessionForm(ChoixProduitMixin, forms.ModelForm):
    """
    Un envoi à DAMS Distribution, sur un écran. Le produit se choisit dans la liste du champ ; s'il n'y est pas
    encore (nouvelle récolte), « Nouveau produit » : son nom et son unité, ajouté à la liste avec l'envoi.
    """

    unite = forms.ChoiceField(
        required=False,
        choices=ProduitAgricole.UNITE_CHOICES,
        initial='unité',
        label="Unité",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = Cession
        fields = ['produit', 'quantite', 'prix_cession', 'date_cession']
        labels = {
            'produit': 'Produit',
            'quantite': 'Quantité',
            'prix_cession': 'Prix de cession (F par unité)',
            'date_cession': "Date d'envoi",
        }
        help_texts = {
            'prix_cession': "Environ 2 000 F de moins que votre prix de vente habituel. Pour information : ni vente, "
                            "ni dette.",
        }
        widgets = {
            'quantite': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01',
                                                 'inputmode': 'decimal'}),
            'prix_cession': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01',
                                                     'inputmode': 'decimal'}),
            'date_cession': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._preparer_choix_produit()
        self.fields['produit'].label_from_instance = lambda p: f"{p.nom_affiche} ({p.unite})"

    def clean_quantite(self):
        quantite = self.cleaned_data.get('quantite')
        if quantite is not None and quantite <= 0:
            raise forms.ValidationError('La quantité doit être supérieure à zéro.')
        return quantite

    def clean_prix_cession(self):
        prix_cession = self.cleaned_data.get('prix_cession')
        if prix_cession is not None and prix_cession <= 0:
            raise forms.ValidationError('Le prix de cession doit être supérieur à zéro.')
        return prix_cession

    def clean(self):
        return self._nettoyer_choix_produit(super().clean())

    def save(self, commit=True):
        self.instance.produit = self._produit_choisi(self.cleaned_data.get('unite') or 'unité')
        return super().save(commit=commit)
