"""Rapport du jour (interface téléphone, `rapport_create.html`) : le rapport, puis une présence par agent actif."""
from django import forms
from django.forms import formset_factory
from django.utils import timezone

from rapports.models import ParticipationAgent, RapportJournalier



def _sans_chiffre(choix):
    """Choix 1 à 5 libellés sans le chiffre (« Très bonne ») : l'écran montre le chiffre sur le bouton."""
    return [(valeur, libelle.split(' - ', 1)[-1]) for valeur, libelle in choix]


class RapportJournalierForm(forms.ModelForm):

    class Meta:
        model = RapportJournalier
        fields = ('date', 'activite_realisee', 'probleme', 'solution', 'resultat_obtenu')
        labels = {
            'date': 'Date des travaux',
            'activite_realisee': 'Activité réalisée',
            'probleme': 'Problème rencontré (facultatif)',
            'solution': 'Solution apportée (facultatif)',
            'resultat_obtenu': 'Résultat obtenu (facultatif)',
        }
        error_messages = {
            'activite_realisee': {'required': "Écrivez l'activité réalisée pour continuer."},
            'date': {'required': "Indiquez la date des travaux."},
        }
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}, format='%Y-%m-%d'),
            'activite_realisee': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'probleme': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'solution': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'resultat_obtenu': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['date'].widget.attrs['max'] = timezone.localdate().isoformat()

    def clean_date(self):
        date = self.cleaned_data['date']
        if date > timezone.localdate():
            raise forms.ValidationError("La date des travaux ne peut pas être dans le futur.")
        return date


class PresenceForm(forms.Form):
    """Un agent actif du responsable technique : présent ou non, et sa note du jour s'il l'est."""

    agent = forms.ModelChoiceField(queryset=None, widget=forms.HiddenInput)
    present = forms.BooleanField(required=False, label='Présent')
    implication = forms.TypedChoiceField(
        label='Implication', choices=_sans_chiffre(ParticipationAgent.NiveauImplication.choices), coerce=int,
        widget=forms.RadioSelect, initial=ParticipationAgent.NiveauImplication.BONNE)
    maitrise = forms.TypedChoiceField(
        label='Maîtrise', choices=_sans_chiffre(ParticipationAgent.NiveauMaitrise.choices), coerce=int,
        widget=forms.RadioSelect, initial=ParticipationAgent.NiveauMaitrise.AUTONOME)
    observation = forms.CharField(required=False, max_length=255, label='Observation courte (facultatif)')

    def __init__(self, *args, agents, **kwargs):
        super().__init__(*args, **kwargs)
        # Seuls les agents actifs du compte connecté : un identifiant d'un autre agent est refusé.
        self.fields['agent'].queryset = agents

    def agent_affiche(self):
        """Agent de la ligne, pour l'écran (valeur envoyée, sinon valeur initiale)."""
        valeur = self['agent'].value()
        return self.fields['agent'].queryset.filter(pk=valeur).first() if valeur else None


class BasePresenceFormSet(forms.BaseFormSet):

    def clean(self):
        if any(self.errors):
            return
        vus = set()
        for form in self.forms:
            agent = form.cleaned_data.get('agent')
            if agent in vus:
                raise forms.ValidationError("Un agent ne figure qu'une fois dans un rapport.")
            vus.add(agent)

    def presences(self):
        """Agents cochés présents : liste de dicts (agent, implication, maitrise, observation)."""
        return [f.cleaned_data for f in self.forms if f.cleaned_data.get('present')]


PresenceFormSet = formset_factory(PresenceForm, formset=BasePresenceFormSet, extra=0)


def presences_formset(agents, data=None):
    """Une ligne par agent actif, dans l'ordre de `agents`."""
    return PresenceFormSet(data, prefix='presence', form_kwargs={'agents': agents},
                           initial=[{'agent': a.pk} for a in agents])
