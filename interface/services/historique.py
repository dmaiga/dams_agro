"""Historique du responsable financier (menu « Plus ») : tout ce qui s'est passé, du plus récent au plus ancien.

Ventes et dépenses saisies, leurs corrections et annulations (`finance.HistoriqueOperation`), envois à DAMS
Distribution et leurs annulations. La reprise du produit des anciennes ventes n'est pas une correction et n'y
figure pas ; les opérations créées par un engagement non plus (elles se gèrent depuis l'engagement)."""
from dataclasses import dataclass
from datetime import datetime

from cessions.models import Cession
from finance.models import HistoriqueOperation
from finance.services import MOTIF_REPRISE, TYPES_DEPENSE, etat, operations_saisies

# Onglets : valeur de `?genre=`, libellé. Le premier est celui par défaut.
GENRES = (('tout', "Tout"), ('vente', "Ventes"), ('depense', "Dépenses"), ('envoi', "Envois"))


@dataclass
class Evenement:
    quand: datetime
    genre: str          # vente, depense, envoi
    titre: str          # « Vente enregistrée », « Dépense corrigée »…
    detail: str
    url: str            # nom d'URL du détail
    pk: int
    ancien: str = ''    # pour une correction : ce qui a changé, avant → après
    motif: str = ''
    alerte: bool = False

    def contient(self, mot):
        return mot in f"{self.titre} {self.detail} {self.ancien} {self.motif}".lower()


def _resume(genre, etat):
    """Résumé d'une opération à partir de son état (`finance.services.etat` : libellés en clé, valeurs en texte)."""
    montant = etat.get('montant')
    montant = f"{HistoriqueOperation.valeur_lisible(montant)} F" if montant is not None else '—'
    if genre == 'vente':
        produit = etat.get('produit') or etat.get('libellé') or 'Vente'
        quantite, prix = etat.get('quantité'), etat.get('prix unitaire')
        if quantite is not None and prix is not None:
            lisible = HistoriqueOperation.valeur_lisible
            return f"{produit}, {lisible(quantite)} × {lisible(prix)} F, {montant}"
        return f"{produit}, {montant}"
    categorie = f" ({etat['catégorie']})" if etat.get('catégorie') else ''
    return f"{etat.get('libellé') or 'Dépense'}{categorie}, {montant}"


def _operations():
    """Chaque opération saisie : son enregistrement puis ses corrections et son annulation, chacune avec les
    valeurs de son moment. L'état d'origine se retrouve en partant de l'état actuel et en remontant les « avant »
    de chaque modification. La reprise du produit n'est pas une correction : ni affichée, ni remontée (le produit est
    montré dès l'enregistrement)."""
    operations = {op.pk: op for op in operations_saisies(('revenu',) + TYPES_DEPENSE)}
    lignes_par_operation = {}
    for ligne in (HistoriqueOperation.objects.filter(operation_id__in=operations)
                  .select_related('utilisateur').order_by('date_action', 'id')):
        lignes_par_operation.setdefault(ligne.operation_id, []).append(ligne)

    for op in operations.values():
        genre = 'vente' if op.operation_type == 'revenu' else 'depense'
        nom = 'Vente' if genre == 'vente' else 'Dépense'
        lignes = lignes_par_operation.get(op.pk, [])
        etat_courant = etat(op)
        lignes = [ligne for ligne in lignes if ligne.motif != MOTIF_REPRISE]
        for ligne in reversed(lignes):
            if ligne.action == HistoriqueOperation.MODIFICATION:
                etat_courant.update(ligne.avant)
        yield Evenement(op.created_at, genre, f"{nom} enregistrée", _resume(genre, etat_courant),
                        f'{genre}_detail', op.pk)
        for ligne in lignes:
            if ligne.action == HistoriqueOperation.ANNULATION:
                yield Evenement(ligne.date_action, genre, f"{nom} annulée", _resume(genre, etat_courant),
                                f'{genre}_detail', op.pk, motif=ligne.motif, alerte=True)
                continue
            etat_courant.update(ligne.apres)
            changements = ", ".join(f"{cle[:1].upper()}{cle[1:]} : {avant} → {apres}"
                                    for cle, avant, apres in ligne.changements)
            yield Evenement(ligne.date_action, genre, f"{nom} corrigée", _resume(genre, etat_courant),
                            f'{genre}_detail', op.pk, ancien=changements, motif=ligne.motif)


def _envois():
    for envoi in Cession.objects.select_related('produit'):
        resume = f"{envoi.produit.nom_affiche}, {envoi.produit.quantite_avec_unite(envoi.quantite)}"
        en_echec = envoi.statut == Cession.STATUT_ECHEC
        yield Evenement(envoi.created_at, 'envoi', "Envoi en échec" if en_echec else "Envoi enregistré", resume,
                        'cession_detail', envoi.pk, motif=envoi.derniere_erreur if en_echec else '',
                        alerte=en_echec)
        if envoi.annulee_le:
            yield Evenement(envoi.annulee_le, 'envoi', "Envoi annulé", resume, 'cession_detail', envoi.pk)


def evenements(genre='tout', recherche=''):
    """Événements du genre demandé (« tout » par défaut), du plus récent au plus ancien ; `recherche` porte sur
    le titre, le détail, l'ancienne valeur et le motif."""
    tous = []
    if genre in ('tout', 'vente', 'depense'):
        tous += [e for e in _operations() if genre in ('tout', e.genre)]
    if genre in ('tout', 'envoi'):
        tous += list(_envois())
    for mot in recherche.lower().split():
        tous = [e for e in tous if e.contient(mot)]
    return sorted(tous, key=lambda e: e.quand, reverse=True)
