"""Reprise des ventes saisies en texte libre : chaque vente est reliée à un produit de la liste unique du champ.

Le produit est reconnu dans le libellé (sans accents ni majuscules, fautes connues comprises : « conbre »). Il est
repris s'il existe déjà dans la liste (même nom sans accents ni majuscules), sinon créé. Le libellé ne change pas ;
la reprise est inscrite à l'historique de la vente. Une vente dont le produit n'est pas reconnu reste sans produit :
l'écran la signale « Produit à préciser » et sa correction permet de le choisir. Les opérations créées par un
engagement ne sont pas des ventes et ne sont pas touchées.
"""
import unicodedata

from django.db import migrations
from django.utils import timezone

# Mot cherché dans le libellé (sans accents, minuscules) → nom du produit.
PRODUITS = (
    ('aubergine', 'Aubergine'),
    ('concombre', 'Concombre'),
    ('conbre', 'Concombre'),
    ('glace', 'Glace'),
    ('gombo', 'Gombo'),
    ('mais', 'Maïs'),
    ('piment', 'Piment'),
    ('tomate', 'Tomate'),
    ('oignon', 'Oignon'),
    ('arachide', 'Arachide'),
    ('niebe', 'Niébé'),
)

MOTIF = "Reprise des ventes saisies en texte libre : produit reconnu dans le libellé."


def _simple(texte):
    sans_accents = unicodedata.normalize('NFKD', texte).encode('ascii', 'ignore').decode()
    return ' '.join(sans_accents.lower().replace("'", ' ').split())


def produit_du_libelle(libelle):
    mots = _simple(libelle).split()
    for cle, nom in PRODUITS:
        if cle in mots:
            return nom
    return None


def reprendre(apps, schema_editor):
    Operation = apps.get_model('finance', 'Operation')
    Historique = apps.get_model('finance', 'HistoriqueOperation')
    ProduitAgricole = apps.get_model('cessions', 'ProduitAgricole')

    produits = {_simple(p.nom): p for p in ProduitAgricole.objects.all()}
    maintenant = timezone.now()
    ventes = Operation.objects.filter(operation_type='revenu', produit_vendu__isnull=True,
                                      engagement_origine__isnull=True, remboursement_origine__isnull=True)
    for vente in ventes:
        nom = produit_du_libelle(vente.label)
        if nom is None:
            continue
        produit = produits.get(_simple(nom))
        if produit is None:
            produit = produits[_simple(nom)] = ProduitAgricole.objects.create(nom=nom)
        Operation.objects.filter(pk=vente.pk).update(produit_vendu=produit)
        Historique.objects.create(operation=vente, action='modification', avant={'produit': None},
                                  apres={'produit': produit.nom}, motif=MOTIF, date_action=maintenant)


def defaire(apps, schema_editor):
    Operation = apps.get_model('finance', 'Operation')
    Historique = apps.get_model('finance', 'HistoriqueOperation')
    Historique.objects.filter(motif=MOTIF).delete()
    Operation.objects.update(produit_vendu=None)


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0014_operation_produit_vendu'),
        ('cessions', '0003_unite_et_annulation'),
        ('engagements', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(reprendre, defaire),
    ]
