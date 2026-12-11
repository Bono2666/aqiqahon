from django.db import migrations, models


def _through(apps):
    Package = apps.get_model('apps', 'Package')
    return Package, Package._meta.get_field('snack_options').remote_field.through


def create_table(apps, schema_editor):
    """Lihat 0018_package_areas: charset default production (latin1) beda dengan tabel lama."""
    Package, through = _through(apps)
    connection = schema_editor.connection
    if connection.vendor != 'mysql':
        schema_editor.create_model(through)
        return

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT table_collation FROM information_schema.tables "
            "WHERE table_schema = DATABASE() AND table_name = %s",
            [Package._meta.db_table],
        )
        row = cursor.fetchone()
        # Sisa tabel kosong dari percobaan migrasi yang gagal.
        if through._meta.db_table in connection.introspection.table_names(cursor):
            cursor.execute('SELECT COUNT(*) FROM %s' % schema_editor.quote_name(through._meta.db_table))
            if cursor.fetchone()[0] == 0:
                cursor.execute('DROP TABLE %s' % schema_editor.quote_name(through._meta.db_table))

    collation = row[0] if row and row[0] else None
    original_sql = schema_editor.sql_create_table
    if collation:
        schema_editor.sql_create_table = original_sql + ' DEFAULT CHARSET=%s COLLATE=%s' % (
            collation.split('_')[0], collation)
    try:
        schema_editor.create_model(through)
    finally:
        schema_editor.sql_create_table = original_sql


def drop_table(apps, schema_editor):
    _, through = _through(apps)
    schema_editor.delete_model(through)


class Migration(migrations.Migration):
    # MySQL/MariaDB tidak bisa menjalankan DDL di dalam transaksi.
    atomic = False

    dependencies = [
        ('apps', '0021_areasales_region'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name='package',
                    name='snack_options',
                    field=models.ManyToManyField(blank=True, related_name='snack_packages', to='apps.equipment'),
                ),
            ],
        ),
        migrations.RunPython(create_table, drop_table),
    ]
