"""Fin des engagements avec DAMS Distribution et des cultures (décisions du 21/12/2026 ; retrait le 23/12/2026).

Engagements : jamais utilisés en production ; depuis le 21/12/2026, l'argent payé par la distribution pour le champ
est une dépense ordinaire côté `dams`, sans échange avec ce dépôt. Cultures : hors du périmètre, jamais utilisées
(seules les 4 cultures créées par la migration d'amorçage existent) ; `dams` ne lit plus `/api/v1/cultures/` depuis
le 22/12/2026.

Les apps `cultures` et `engagements` sont retirées du code : cette migration supprime leurs tables, leurs lignes de
`django_migrations` et leurs types de contenu (les permissions suivent). Elle refuse de tourner s'il reste un
engagement, une fiche, une récolte ou un rapport de culture.
"""
from django.db import migrations

TABLES = [  # tables filles d'abord
    'engagements_remboursementengagement',
    'engagements_engagementfinancier',
    'cultures_participationculture',
    'cultures_rapportculture',
    'cultures_passagerecolte',
    'cultures_besoinculture',
    'cultures_ficheculture',
    'cultures_culture',
]
TABLES_A_VERIFIER = [
    'engagements_engagementfinancier',
    'cultures_ficheculture',
    'cultures_passagerecolte',
    'cultures_rapportculture',
]
APPS = ('cultures', 'engagements')


def refuser_s_il_reste_des_donnees(apps, schema_editor):
    connexion = schema_editor.connection
    existantes = set(connexion.introspection.table_names())
    with connexion.cursor() as curseur:
        for table in TABLES_A_VERIFIER:
            if table in existantes:
                curseur.execute(f'SELECT COUNT(*) FROM {table}')
                if curseur.fetchone()[0]:
                    raise RuntimeError(f"La table {table} contient des lignes : à traiter avant de retirer l'app.")


def supprimer_tables_et_traces(apps, schema_editor):
    connexion = schema_editor.connection
    existantes = set(connexion.introspection.table_names())
    cascade = ' CASCADE' if connexion.vendor == 'postgresql' else ''
    with connexion.cursor() as curseur:
        for table in TABLES:
            if table in existantes:
                curseur.execute(f'DROP TABLE {table}{cascade}')
        curseur.execute('DELETE FROM django_migrations WHERE app IN (%s, %s)', APPS)
    ContentType = apps.get_model('contenttypes', 'ContentType')
    ContentType.objects.filter(app_label__in=APPS).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0016_retirer_stock_et_repartition'),
        ('contenttypes', '0002_remove_content_type_name'),
    ]

    operations = [
        migrations.RunPython(refuser_s_il_reste_des_donnees, migrations.RunPython.noop),
        migrations.RunPython(supprimer_tables_et_traces, migrations.RunPython.noop),
    ]
