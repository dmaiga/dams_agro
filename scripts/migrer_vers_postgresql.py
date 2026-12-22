"""Migration des données de DAMS Agro de SQLite vers PostgreSQL (étape 5 de la feuille de route).

    python scripts/migrer_vers_postgresql.py                       # source : db.sqlite3 ; cible : la base DB_* du .env
    python scripts/migrer_vers_postgresql.py --source chemin.sqlite3
    python scripts/migrer_vers_postgresql.py --remplacer           # vide la cible si elle contient déjà des données

Étapes (la cible est la base PostgreSQL décrite par DB_NAME, DB_USER… dans le .env) :
  1. la source doit avoir toutes ses migrations appliquées (sinon : DB_ENGINE=sqlite python manage.py migrate) ;
  2. export de la source (dumpdata, clés primaires gardées, clés étrangères naturelles pour les types de contenu et
     les permissions, que la cible recrée elle-même) ;
  3. cible : migrations appliquées ; refus si elle contient déjà des données, sauf avec --remplacer (flush) ;
  4. chargement (loaddata), puis compteurs d'identifiants recalés (sqlsequencereset) ;
  5. vérification : export de la cible, comparé enregistrement par enregistrement à celui de la source ; nombre de
     lignes par modèle et totaux d'argent affichés. Un écart fait échouer le script.

Rien n'est modifié dans la source. Le fichier d'export reste dans un dossier temporaire supprimé à la fin.
"""
import argparse
from decimal import Decimal
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
EXCLUS = ['contenttypes', 'auth.permission', 'sessions']

# Calculé dans chaque base : nombre de lignes par modèle et totaux qui doivent tomber juste.
BILAN = """
import json
from django.apps import apps
from django.db.models import Sum
from finance.models import Operation
from cessions.models import Cession
comptes = {m._meta.label: m.objects.count() for m in apps.get_models() if m._meta.app_label not in ('contenttypes', 'sessions') and m._meta.label != 'auth.Permission'}
argent = {
    'ventes': str(Operation.objects.filter(operation_type='revenu').aggregate(t=Sum('amount'))['t']),
    'depenses': str(Operation.objects.filter(operation_type='depense').aggregate(t=Sum('amount'))['t']),
    'quantites_envoyees': str(Cession.objects.aggregate(t=Sum('quantite'))['t']),
}
print('BILAN' + json.dumps({'comptes': comptes, 'argent': argent}))
"""


def environnement(source=None):
    # PYTHONUTF8 : sous Windows, dumpdata -o écrit sinon dans l'encodage du système (cp1252) et échoue sur un
    # caractère hors de cet encodage.
    env = dict(os.environ, PYTHONUTF8='1')
    if source:
        env.update(DB_ENGINE='sqlite', SQLITE_PATH=str(source))
    else:
        env['DB_ENGINE'] = 'postgresql'
    return env


def manage(*arguments, source=None, sortie=False):
    resultat = subprocess.run([PYTHON, 'manage.py', *arguments], cwd=RACINE, env=environnement(source),
                              capture_output=sortie, text=True, encoding='utf-8')
    if resultat.returncode != 0:
        if sortie:
            print(resultat.stdout, resultat.stderr)
        raise SystemExit(f"Échec : manage.py {' '.join(arguments)}")
    return resultat.stdout if sortie else None


def exporter(fichier, source=None):
    exclusions = [option for app in EXCLUS for option in ('-e', app)]
    manage('dumpdata', '--natural-foreign', *exclusions, '--indent', '0', '-o', str(fichier), source=source)
    return json.loads(Path(fichier).read_text(encoding='utf-8'))


def bilan(source=None):
    sortie = manage('shell', '-c', BILAN, source=source, sortie=True)
    ligne = next(ligne for ligne in sortie.splitlines() if ligne.startswith('BILAN'))
    return json.loads(ligne[len('BILAN'):])


def canonique(enregistrements):
    """Enregistrements comparables d'une base à l'autre (listes de relations multiples triées)."""
    resultat = []
    for e in enregistrements:
        champs = {k: sorted(v, key=str) if isinstance(v, list) else v for k, v in e['fields'].items()}
        resultat.append(json.dumps({'model': e['model'], 'pk': e.get('pk'), 'fields': champs}, sort_keys=True))
    return sorted(resultat)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--source', default=str(RACINE / 'db.sqlite3'))
    parser.add_argument('--remplacer', action='store_true')
    options = parser.parse_args()
    source = Path(options.source).resolve()
    if not source.exists():
        raise SystemExit(f"Source introuvable : {source}")

    print(f"1. Source {source} : migrations")
    if '[ ]' in manage('showmigrations', '--plan', source=source, sortie=True):
        raise SystemExit("La source a des migrations non appliquées : DB_ENGINE=sqlite python manage.py migrate d'abord.")

    with tempfile.TemporaryDirectory() as dossier:
        print("2. Export de la source")
        donnees_source = exporter(Path(dossier) / 'source.json', source=source)
        bilan_source = bilan(source=source)

        print("3. Cible PostgreSQL : migrations")
        manage('migrate', '--noinput')
        bilan_cible = bilan()
        if any(bilan_cible['comptes'].get(m) for m in ('finance.Operation', 'users.User', 'rapports.RapportJournalier')):
            if not options.remplacer:
                raise SystemExit("La cible contient déjà des données : relancer avec --remplacer pour la vider d'abord.")
            print("   cible vidée (--remplacer)")
            manage('flush', '--noinput')

        print(f"4. Chargement de {len(donnees_source)} enregistrements, puis compteurs d'identifiants")
        manage('loaddata', str(Path(dossier) / 'source.json'))
        applications = sorted({e['model'].split('.')[0] for e in donnees_source})
        sql = manage('sqlsequencereset', *applications, sortie=True)
        manage('shell', '-c', f"from django.db import connection\nconnection.cursor().execute({sql!r})")

        print("5. Vérification")
        donnees_cible = exporter(Path(dossier) / 'cible.json')
        bilan_cible = bilan()

    ecarts = [m for m in bilan_source['comptes'] if bilan_source['comptes'][m] != bilan_cible['comptes'].get(m)]
    identiques = canonique(donnees_source) == canonique(donnees_cible)

    def montant(valeur):
        # « 1227100 » (SQLite) et « 1227100.00 » (PostgreSQL) sont le même montant.
        return None if valeur in (None, 'None') else Decimal(valeur)

    argent_ok = {cle: montant(v) == montant(bilan_cible['argent'][cle]) for cle, v in bilan_source['argent'].items()}
    for modele, nombre in sorted(bilan_source['comptes'].items()):
        if nombre:
            print(f"   {modele:<38} {nombre:>6}  {'OK' if bilan_cible['comptes'].get(modele) == nombre else 'ÉCART'}")
    for cle, valeur in bilan_source['argent'].items():
        print(f"   {cle:<38} {valeur:>12}  {'OK' if argent_ok[cle] else 'ÉCART'}")
    print(f"   enregistrements identiques un à un : {'OK' if identiques else 'ÉCART'} ({len(donnees_cible)})")
    if ecarts or not identiques or not all(argent_ok.values()):
        raise SystemExit("ÉCHEC : la cible ne correspond pas à la source (voir ci-dessus).")
    print("\nMigration vérifiée : la base PostgreSQL contient exactement les données de la source.")


if __name__ == '__main__':
    main()
