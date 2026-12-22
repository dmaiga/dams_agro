"""Menu de l'interface téléphone (`interface/templates/base_operations.html`), d'après les maquettes de
`docs/design/maquette/`, sans la partie cultures ni le stock (décisions du 21/12/2026).

Une seule source pour la barre du bas (téléphone), le menu « Plus » et le menu latéral (ordinateur). Une entrée
s'ajoute ici avec le même contrôle d'accès que sa vue : le responsable financier (`type_user='finance'`) et le
responsable technique (`type_user='superviseur'`) ont chacun leur menu ; un autre compte n'en a pas.
"""
from dataclasses import dataclass, field

from cessions.models import Cession


@dataclass(frozen=True)
class Entree:
    libelle: str
    url: str                      # nom d'URL Django
    icone: str                    # classe Font Awesome, sans le préfixe « fa-solid »
    actif_sur: tuple = field(default=())   # autres noms d'URL qui allument l'entrée
    compteur: int = 0             # choses à traiter : affiché en pastille, et sur le bouton « Plus »

    def est_active(self, nom_vue):
        return nom_vue == self.url or nom_vue in self.actif_sur


def _financier():
    barre = [
        Entree("Accueil", 'accueil', 'fa-house'),
        Entree("Ventes", 'vente_list', 'fa-cart-shopping', ('vente_create', 'vente_detail', 'vente_update')),
        Entree("Dépenses", 'depense_list', 'fa-file-invoice', ('depense_create', 'depense_detail', 'depense_update')),
        Entree("Envois", 'cession_list', 'fa-truck', ('cession_create', 'cession_detail'),
               compteur=Cession.objects.filter(statut=Cession.STATUT_ECHEC).count()),
    ]
    plus = [
        ("Argent", [
            Entree("Catégories", 'category_list', 'fa-tags'),
            # Ancien écran (engagements gardés tels quels) : remboursements à saisir côté champ.
            Entree("Engagements", 'engagement_list', 'fa-handshake', ('engagement_detail', 'remboursement_create')),
        ]),
        ("Suivi", [
            Entree("Historique", 'historique', 'fa-clock-rotate-left'),
        ]),
    ]
    return "Responsable financier", barre, plus


def _technique():
    barre = [
        Entree("Accueil", 'accueil', 'fa-house'),
        Entree("Rapports", 'rapport_list', 'fa-clipboard-list', ('rapport_create', 'rapport_detail')),
        Entree("Agents", 'agent_list', 'fa-users', ('agent_create', 'agent_update')),
    ]
    return "Responsable technique", barre, []


def menu(request):
    """Menu du compte connecté, ou None s'il n'a pas l'interface téléphone (anonyme, compte sans rôle).

    Renvoie {'role', 'barre', 'plus', 'plus_actif', 'plus_a_traiter'} ; chaque entrée porte `actif` pour la page."""
    user = request.user
    if not user.is_authenticated:
        return None
    if user.type_user == 'finance':
        role, barre, plus = _financier()
    elif user.type_user == 'superviseur':
        role, barre, plus = _technique()
    else:
        return None

    nom_vue = request.resolver_match.view_name if request.resolver_match else ''

    def marquer(entrees):
        return [{'entree': e, 'actif': e.est_active(nom_vue)} for e in entrees]

    plus = [(titre, marquer(entrees)) for titre, entrees in plus]
    return {
        'role': role,
        'barre': marquer(barre),
        'plus': plus,
        'plus_actif': any(e['actif'] for _, entrees in plus for e in entrees),
        'plus_a_traiter': sum(e['entree'].compteur for _, entrees in plus for e in entrees),
    }
