"""Contrôles locaux de DAMS Agro : la même chose qu'une intégration continue, sur ce poste (sur le modèle de dams).

    python scripts/ci_locale.py           # tout : avant chaque git push (.githooks/pre-push)
    python scripts/ci_locale.py --rapide  # sans les tests : avant chaque commit (.githooks/pre-commit)

Étapes, dans l'ordre (un échec n'arrête pas les suivantes : on voit tout d'un coup) :
  1. lint (ruff, tout le dépôt, qui est propre) ;
  2. migrations : aucun changement de modèle sans sa migration ;
  3. contrat de l'API : docs/api/openapi.yaml correspond au code (sinon : `python manage.py spectacular
     --file docs/api/openapi.yaml`, et relire ce qui change pour `dams`) ;
  4. tests (manage.py test), sauf avec --rapide.

Activer les crochets une fois par poste :
    git config core.hooksPath .githooks
"""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
SCHEMA = RACINE / 'docs' / 'api' / 'openapi.yaml'


def lancer(nom, commande):
    debut = time.time()
    print(f"\n=== {nom} ===", flush=True)
    resultat = subprocess.run(commande, cwd=RACINE)
    return nom, resultat.returncode == 0, time.time() - debut


def verifier_schema():
    """Génère le schéma OpenAPI et le compare à celui du dépôt (fins de ligne ignorées)."""
    debut = time.time()
    print("\n=== Contrat de l'API (docs/api/openapi.yaml) ===", flush=True)
    with tempfile.TemporaryDirectory() as dossier:
        genere = Path(dossier) / 'openapi.yaml'
        resultat = subprocess.run([PYTHON, 'manage.py', 'spectacular', '--file', str(genere), '--validate',
                                   '--fail-on-warn'], cwd=RACINE)
        a_jour = (resultat.returncode == 0 and SCHEMA.exists()
                  and genere.read_text(encoding='utf-8').splitlines() == SCHEMA.read_text(encoding='utf-8').splitlines())
    if resultat.returncode == 0 and not a_jour:
        print("docs/api/openapi.yaml ne correspond plus au code : le régénérer et vérifier l'effet sur dams.")
    return "Contrat de l'API", a_jour, time.time() - debut


def main(arguments):
    rapide = '--rapide' in arguments
    resultats = [
        lancer("Lint (ruff)", [PYTHON, '-m', 'ruff', 'check', '.', '--quiet']),
        lancer("Migrations à jour", [PYTHON, 'manage.py', 'makemigrations', '--check', '--dry-run']),
        verifier_schema(),
    ]
    if not rapide:
        resultats.append(lancer("Tests", [PYTHON, 'manage.py', 'test', '--parallel', 'auto', '-v', '1']))

    print("\n=== Bilan ===")
    for nom, ok, duree in resultats:
        print(f"  {'OK    ' if ok else 'ÉCHEC '} {nom} ({duree:.0f} s)")
    echecs = [nom for nom, ok, _ in resultats if not ok]
    if echecs:
        print(f"\nÉchec : {', '.join(echecs)}.")
        return 1
    print("\nTout est vert.")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
