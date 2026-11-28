from django.db import migrations, models


def _through(apps):
    Package = apps.get_model('apps', 'Package')
    return Package, Package._meta.get_field('areas').remote_field.through


def create_package_areas_table(apps, schema_editor):
    Package, through = _through(apps)
    connection = schema_editor.connection
    if connection.vendor != 'mysql':
        schema_editor.create_model(through)
        return

    # Default charset database production adalah latin1, sedangkan tabel lama utf8mb4.
    # Foreign key MySQL/MariaDB wajib charset sama, jadi ikuti collation tabel paket.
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


def drop_package_areas_table(apps, schema_editor):
    _, through = _through(apps)
    schema_editor.delete_model(through)


class Migration(migrations.Migration):
    # MySQL/MariaDB tidak bisa menjalankan DDL di dalam transaksi.
    atomic = False

    dependencies = [
        ('apps', '0017_fix_super_plus_cooking_price'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name='package',
                    name='areas',
                    field=models.ManyToManyField(blank=True, related_name='packages', to='apps.areasales'),
                ),
            ],
        ),
        migrations.RunPython(create_package_areas_table, drop_package_areas_table),
    ]
