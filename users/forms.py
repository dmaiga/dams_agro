from django import forms
from users.models import Agent

class LoginForm(forms.Form):

    phone_number = forms.CharField(
        label='Numéro de téléphone',
        widget=forms.TextInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Ex: 70000000',
            }
        )
    )

    password = forms.CharField(
        label='Mot de passe',
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Mot de passe',
            }
        )
    )



class AgentForm(forms.ModelForm):
    """Ajout et modification d'un agent (écran unique de l'interface téléphone)."""

    class Meta:
        model = Agent
        fields = ['prenom', 'nom', 'telephone', 'actif', 'note']
        labels = {
            'prenom': 'Prénom',
            'nom': 'Nom',
            'telephone': 'Téléphone (facultatif)',
            'actif': 'Agent actif',
            'note': 'Note (facultatif)',
        }
        help_texts = {
            'actif': "Un agent inactif reste dans l'historique mais ne se propose plus dans les rapports.",
        }
        widgets = {
            'prenom': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'off'}),
            'nom': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'off'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control', 'type': 'tel', 'inputmode': 'tel'}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
