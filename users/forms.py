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
    """Ajout et modification d'un agent : prénom, nom, téléphone. Un agent ajouté est actif ; on le désactive (ou le
    réactive) depuis sa fiche, par une action à part (`agent_activer`)."""

    class Meta:
        model = Agent
        fields = ['prenom', 'nom', 'telephone']
        labels = {
            'prenom': 'Prénom',
            'nom': 'Nom',
            'telephone': 'Téléphone (facultatif)',
        }
        widgets = {
            'prenom': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'off'}),
            'nom': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'off'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control', 'type': 'tel', 'inputmode': 'tel'}),
        }
