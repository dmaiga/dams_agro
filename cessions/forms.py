from django import forms

from cessions.models import Cession, ProduitAgricole


class CessionForm(forms.ModelForm):
    """
    Un envoi à DAMS Distribution. Le produit se choisit dans la liste du
    champ ; s'il n'y est pas encore (nouvelle récolte), on tape son nom et
    son unité : il est ajouté à la liste en même temps que l'envoi.
    """

    nouveau_produit = forms.CharField(
        required=False,
        max_length=150,
        label="Ou nouveau produit",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'ex. piment',
            'autocomplete': 'off',
        }),
    )

    unite = forms.ChoiceField(
        required=False,
        choices=ProduitAgricole.UNITE_CHOICES,
        initial='kg',
        label="Unité du nouveau produit",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = Cession

        fields = [
            'produit',
            'quantite',
            'prix_cession',
            'date_cession',
        ]

        widgets = {

            'produit': forms.Select(
                attrs={
                    'class': 'form-select',
                }
            ),

            'quantite': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'inputmode': 'decimal',
                }
            ),

            'prix_cession': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'inputmode': 'decimal',
                }
            ),

            'date_cession': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                },
                format='%Y-%m-%d',
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['produit'].required = False
        self.fields['produit'].empty_label = 'Choisir un produit'
        self.fields['produit'].label_from_instance = lambda p: f"{p.nom} ({p.unite})"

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
        cleaned_data = super().clean()
        produit = cleaned_data.get('produit')
        nom = ' '.join((cleaned_data.get('nouveau_produit') or '').split())
        cleaned_data['nouveau_produit'] = nom

        if produit and nom:
            raise forms.ValidationError(
                "Choisissez un produit de la liste ou tapez un nouveau produit, pas les deux."
            )
        if not produit and not nom:
            self.add_error('produit', "Choisissez un produit ou tapez le nom d'un nouveau produit.")

        return cleaned_data

    def save(self, commit=True):
        nom = self.cleaned_data.get('nouveau_produit')
        if nom:
            existant = ProduitAgricole.objects.filter(nom__iexact=nom).first()
            self.instance.produit = existant or ProduitAgricole.objects.create(
                nom=nom[:1].upper() + nom[1:],
                unite=self.cleaned_data.get('unite') or 'kg',
            )
        return super().save(commit=commit)
