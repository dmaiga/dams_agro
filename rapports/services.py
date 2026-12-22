"""Rapports du responsable technique : enregistrement et recherche."""
from django.db import transaction
from django.db.models import Count, Q

from rapports.models import ParticipationAgent, RapportJournalier


def agents_proposes(superviseur):
    """Agents proposés dans un rapport : actifs, du responsable technique seulement, triés par nom."""
    return superviseur.agents.filter(actif=True).order_by('nom', 'prenom')


@transaction.atomic
def creer_rapport(superviseur, donnees, presences):
    """Enregistre le rapport et ses agents présents ensemble : tout ou rien.

    `donnees` : champs validés du rapport ; `presences` : dicts (agent, implication, maitrise, observation) d'agents
    déjà vérifiés comme actifs et à ce superviseur (`rapports.forms.PresenceForm`)."""
    rapport = RapportJournalier.objects.create(superviseur=superviseur, **donnees)
    ParticipationAgent.objects.bulk_create([
        ParticipationAgent(rapport=rapport, agent=p['agent'], implication=p['implication'],
                           maitrise=p['maitrise'], observation=p.get('observation', ''))
        for p in presences
    ])
    return rapport


def rapports_du_superviseur(superviseur, recherche='', mois=None):
    """Rapports de `superviseur` seulement, du plus récent au plus ancien, avec `nb_agents`.

    `recherche` porte sur l'activité, le problème, la solution et le résultat ; `mois` est une date du mois voulu."""
    rapports = (RapportJournalier.objects.filter(superviseur=superviseur)
                .annotate(nb_agents=Count('participants'))
                .order_by('-date', '-created_at'))
    if mois:
        rapports = rapports.filter(date__year=mois.year, date__month=mois.month)
    for mot in recherche.split():
        rapports = rapports.filter(Q(activite_realisee__icontains=mot) | Q(probleme__icontains=mot)
                                   | Q(solution__icontains=mot) | Q(resultat_obtenu__icontains=mot))
    return rapports


def mois_des_rapports(superviseur):
    """Mois où `superviseur` a écrit au moins un rapport, du plus récent au plus ancien (filtre de la liste)."""
    return RapportJournalier.objects.filter(superviseur=superviseur).dates('date', 'month', order='DESC')
