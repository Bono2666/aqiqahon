from django.db import migrations
from django.utils import timezone


# Gambar "Pilihan Snack - 1 box 4 pcs" untuk cabang Depok, Bogor dan Jakarta Selatan (urutan gambar).
# 'Lapis PP' di gambar memakai snack 'Lapis / PP' yang sudah ada.
SNACKS = [
    'Risol', 'Bolu Kukus', 'Lemper', 'Srikaya', 'Dadar Gulung', 'Onde-Onde',
    'Cente Manis Kacang Hijau', 'Cente Manis Pacar Cina', 'Nagasari', 'Putri Ayu',
    'Talam', 'Bugis', 'Lapis / PP',
]
AREAS = ['DEPOK', 'BOGOR', 'JAKSL']
SUFFIX = '-DBJ'
COMPONENTS = [
    'Rice', 'MainCuisine', 'SubCuisine', 'SideCuisine1', 'SideCuisine2', 'SideCuisine3',
    'SideCuisine4', 'SideCuisine5', 'Bag', 'Beverage', 'Other', 'Souvenir', 'Pack', 'Addon',
]


def duplicate_snack_packages(apps, schema_editor):
    Equipment = apps.get_model('apps', 'Equipment')
    Package = apps.get_model('apps', 'Package')
    AreaSales = apps.get_model('apps', 'AreaSales')
    now = timezone.now()

    areas = list(AreaSales.objects.filter(area_id__in=AREAS))
    if len(areas) != len(AREAS):
        return
    originals = [p for p in Package.objects.filter(snack_box=True) if not p.package_id.endswith(SUFFIX)]
    other_areas = list(AreaSales.objects.exclude(area_id__in=AREAS))
    old_snacks = list(Equipment.objects.filter(tipe='Snack'))

    new_snacks = []
    number = 1
    for name in SNACKS:
        snack = Equipment.objects.filter(equipment_name__iexact=name, tipe='Snack').first()
        if snack is None:
            while Equipment.objects.filter(equipment_id='SNK%02d' % number).exists():
                number += 1
            snack = Equipment.objects.create(
                equipment_id='SNK%02d' % number, equipment_name=name, tipe='Snack',
                entry_date=now, entry_by='system', update_date=now, update_by='system',
            )
        new_snacks.append(snack)

    for original in originals:
        new_id = original.package_id + SUFFIX
        if Package.objects.filter(package_id=new_id).exists():
            continue
        fields = {
            f.attname: getattr(original, f.attname)
            for f in Package._meta.concrete_fields if f.name != 'package_id'
        }
        fields.update(entry_date=now, entry_by='system', update_date=now, update_by='system')
        copy = Package.objects.create(package_id=new_id, **fields)
        copy.areas.set(areas)
        copy.snack_options.set(new_snacks)

        for model_name in COMPONENTS:
            model = apps.get_model('apps', model_name)
            rows = list(model.objects.filter(package_id=original.package_id).order_by('pk'))
            for row in rows:
                row.pk = None
                row._state.adding = True
                row.package_id = new_id
                row.entry_date = row.update_date = now
                row.entry_by = row.update_by = 'system'
            model.objects.bulk_create(rows)

        # Paket asli: snack lama, dan hanya untuk cabang selain Depok/Bogor/Jaksel.
        original.snack_options.set(old_snacks)
        if original.areas.exists():
            original.areas.remove(*areas)
        else:
            original.areas.set(other_areas)


class Migration(migrations.Migration):

    dependencies = [
        ('apps', '0022_package_snack_options'),
    ]

    operations = [
        migrations.RunPython(duplicate_snack_packages, migrations.RunPython.noop),
    ]
