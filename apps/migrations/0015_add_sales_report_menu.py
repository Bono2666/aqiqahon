from django.db import migrations
from django.utils import timezone


def add_menu(apps, schema_editor):
    Menu = apps.get_model('apps', 'Menu')
    Menu.objects.get_or_create(
        menu_id='SALES-REPORT',
        defaults={
            'menu_name': 'Laporan Penjualan',
            'menu_remark': 'Laporan penjualan bulanan per cabang (Export Excel)',
            'entry_date': timezone.now(),
            'entry_by': 'system',
            'update_date': timezone.now(),
            'update_by': 'system',
        },
    )


class Migration(migrations.Migration):

    dependencies = [
        ('apps', '0014_package_goat_type2'),
    ]

    operations = [
        migrations.RunPython(add_menu, migrations.RunPython.noop),
    ]
