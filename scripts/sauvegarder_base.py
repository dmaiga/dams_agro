"""Sauvegarde de la base PostgreSQL de DAMS Agro (pg_dump), avec vérification par restauration.

    python scripts/sauvegarder_base.py              # sauvegardes/dams_agro_AAAAMMJJ_HHMM.dump
    python scripts/sauvegarder_base.py --verifier   # puis restauration dans une base temporaire et comparaison
    python scripts/sauvegarder_base.py --garder 14  # ne garde que les 14 sauvegardes les plus récentes (défaut : 30)

La base est celle du .env (DB_NAME, DB_USER…). Format personnalisé de pg_dump (compressé, restaurable table par table :
`pg_restore -d <base> <fichier>`). Le dossier `SAUVEGARDE_DOSSIER` (défaut : sauvegardes/ à la racine, ignoré par git)
doit être copié hors de la machine (règle 3-2-1). À planifier chaque jour sur le serveur (tâche planifiée ou cron) avec
--verifier. `pg_dump` et `pg_restore` sont cherchés dans le PATH, sinon dans `PG_BIN`.
"""
import argparse
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import psycopg
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent.parent
load_dotenv(RACINE / '.env')

BASE = os.getenv('DB_NAME')
CONNEXION = dict(user=os.getenv('DB_USER', ''), password=os.getenv('DB_PASSWORD', ''),
                 host=os.getenv('DB_HOST', 'localhost'), port=os.getenv('DB_PORT', '5432'))


def outil(nom):
    chemin = shutil.which(nom) or (Path(os.getenv('PG_BIN', '')) / f'{nom}.exe' if os.name == 'nt' else
                                   Path(os.getenv('PG_BIN', '')) / nom)
    if not chemin or not Path(chemin).exists():
        raise SystemExit(f"{nom} introuvable : l'ajouter au PATH ou définir PG_BIN.")
    return str(chemin)


def lancer(commande):
    env = dict(os.environ, PGPASSWORD=CONNEXION['password'])
    arguments = ['-h', CONNEXION['host'], '-p', str(CONNEXION['port']), '-U', CONNEXION['user']]
    resultat = subprocess.run([commande[0], *arguments, *commande[1:]], env=env, capture_output=True, text=True)
    if resultat.returncode != 0:
        raise SystemExit(f"Échec de {Path(commande[0]).name} : {resultat.stderr.strip()}")


def lignes_par_table(base):
    with psycopg.connect(dbname=base, **CONNEXION) as connexion:
        tables = [t for (t,) in connexion.execute(
            "select tablename from pg_tables where schemaname = 'public' order by tablename")]
        return {t: connexion.execute(f'select count(*) from "{t}"').fetchone()[0] for t in tables}


def verifier(fichier):
    temporaire = f'{BASE}_verif_restauration'
    with psycopg.connect(dbname=BASE, autocommit=True, **CONNEXION) as connexion:
        connexion.execute(f'DROP DATABASE IF EXISTS "{temporaire}"')
        connexion.execute(f'CREATE DATABASE "{temporaire}" TEMPLATE template0')
    try:
        lancer([outil('pg_restore'), '--no-owner', '-d', temporaire, str(fichier)])
        origine, restauree = lignes_par_table(BASE), lignes_par_table(temporaire)
    finally:
        with psycopg.connect(dbname=BASE, autocommit=True, **CONNEXION) as connexion:
            connexion.execute(f'DROP DATABASE IF EXISTS "{temporaire}"')
    ecarts = {t: (n, restauree.get(t)) for t, n in origine.items() if restauree.get(t) != n}
    if ecarts:
        raise SystemExit(f"ÉCHEC : la restauration ne correspond pas à la base ({ecarts}).")
    print(f"Restauration vérifiée : {len(origine)} tables, {sum(origine.values())} lignes, identiques.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--verifier', action='store_true')
    parser.add_argument('--garder', type=int, default=30)
    options = parser.parse_args()
    if not BASE:
        raise SystemExit("DB_NAME manquante dans le .env.")

    dossier = Path(os.getenv('SAUVEGARDE_DOSSIER') or RACINE / 'sauvegardes')
    dossier.mkdir(parents=True, exist_ok=True)
    fichier = dossier / f"{BASE}_{datetime.now():%Y%m%d_%H%M%S}.dump"
    lancer([outil('pg_dump'), '-F', 'c', '-f', str(fichier), BASE])
    print(f"Sauvegarde : {fichier} ({fichier.stat().st_size // 1024} Ko)")

    if options.verifier:
        verifier(fichier)

    anciennes = sorted(dossier.glob(f'{BASE}_*.dump'))[:-options.garder]
    for ancienne in anciennes:
        ancienne.unlink()
    if anciennes:
        print(f"{len(anciennes)} ancienne(s) sauvegarde(s) supprimée(s) (on garde les {options.garder} dernières).")


if __name__ == '__main__':
    sys.exit(main())
