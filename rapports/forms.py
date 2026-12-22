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
        fields = ('date', 'activite_realisee', 'probleme', 'solution')
        labels = {
            'date': 'Date des travaux',
            'activite_realisee': 'Activité réalisée',
            'probleme': 'Problème rencontré',
            'solution': 'Solution apportée',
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

    agent = forms.TypedChoiceField(coerce=int, widget=forms.HiddenInput,
                                   error_messages={'invalid_choice': "Cet agent ne peut pas être noté."})
    present = forms.BooleanField(required=False, label='Présent')
    implication = forms.TypedChoiceField(
        label='Implication', choices=_sans_chiffre(ParticipationAgent.NiveauImplication.choices), coerce=int,
        widget=forms.RadioSelect, initial=ParticipationAgent.NiveauImplication.BONNE)
    maitrise = forms.TypedChoiceField(
        label='Maîtrise', choices=_sans_chiffre(ParticipationAgent.NiveauMaitrise.choices), coerce=int,
        widget=forms.RadioSelect, initial=ParticipationAgent.NiveauMaitrise.AUTONOME)
    observation = forms.CharField(required=False, max_length=255, label='Observation courte (facultatif)')

    def __init__(self, *args, agents_par_pk, **kwargs):
        super().__init__(*args, **kwargs)
        # Seuls les agents actifs du compte connecté : un identifiant d'un autre agent est refusé. Les agents sont lus
        # une fois pour tout le formulaire (presences_formset), pas une fois par ligne.
        self.agents_par_pk = agents_par_pk
        self.fields['agent'].choices = [(pk, str(agent)) for pk, agent in agents_par_pk.items()]

    def clean_agent(self):
        return self.agents_par_pk[self.cleaned_data['agent']]

    def agent_affiche(self):
        """Agent de la ligne, pour l'écran (valeur envoyée, sinon valeur initiale), sans requête."""
        try:
            return self.agents_par_pk.get(int(self['agent'].value()))
        except (TypeError, ValueError):
            return None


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
    agents_par_pk = {a.pk: a for a in agents}
    return PresenceFormSet(data, prefix='presence', form_kwargs={'agents_par_pk': agents_par_pk},
                           initial=[{'agent': pk} for pk in agents_par_pk])
