from decimal import Decimal

from django.db import migrations

OLD_PRICE = Decimal(470000)
NEW_PRICE = Decimal(475000)
NO_COOKING_DASHBOARDS = {'NAMPN'}


def package_cooking_price(package, prices):
    qty = package.quantity or 0
    if qty <= 0 or not package.goat_type_id:
        return Decimal(0)
    if 'mentah' in (package.package_name or '').lower():
        return Decimal(0)
    if package.dashboard_id in NO_COOKING_DASHBOARDS:
        return Decimal(0)
    first = prices.get(package.goat_type_id, Decimal(0))
    if package.goat_type2_id:
        second = prices.get(package.goat_type2_id, Decimal(0))
        return first + second * max(qty - 1, 1)
    return first * qty


def fix_super_plus(apps, schema_editor):
    """Biaya masak Super+ dikoreksi dari 470.000 menjadi 475.000."""
    GoatType = apps.get_model('apps', 'GoatType')
    Package = apps.get_model('apps', 'Package')
    OrderPackage = apps.get_model('apps', 'OrderPackage')

    if not GoatType.objects.filter(goat_type_id='SUPRP', cooking_price=OLD_PRICE).update(cooking_price=NEW_PRICE):
        return

    new_prices = dict(GoatType.objects.values_list('goat_type_id', 'cooking_price'))
    old_prices = {**new_prices, 'SUPRP': OLD_PRICE}

    packages = Package.objects.filter(quantity__gt=0).filter(goat_type_id='SUPRP') | \
        Package.objects.filter(quantity__gt=0).filter(goat_type2_id='SUPRP')
    for package in packages:
        old_value = package_cooking_price(package, old_prices)
        new_value = package_cooking_price(package, new_prices)
        # Hanya paket yang nilainya masih hasil hitung otomatis (belum diubah manual).
        if package.cooking_price != old_value or old_value == new_value:
            continue
        Package.objects.filter(pk=package.pk).update(cooking_price=new_value)
        OrderPackage.objects.filter(package_id=package.pk, cooking_price=old_value).update(cooking_price=new_value)


class Migration(migrations.Migration):

    dependencies = [
        ('apps', '0016_cooking_price'),
    ]

    operations = [
        migrations.RunPython(fix_super_plus, migrations.RunPython.noop),
    ]
