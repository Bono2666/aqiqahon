from decimal import Decimal

from django.db import migrations, models
from django.db.models import OuterRef, Subquery


# Biaya masak per ekor sesuai Daftar Harga Kambing Aqiqah (sama untuk betina & jantan).
GOAT_TYPE_COOKING_PRICE = {
    'TYPEA': 370000,   # Tipe A
    'TYPEB': 370000,   # Tipe B
    'TYPEC': 425000,   # Tipe C
    'TYPED': 425000,   # Tipe D
    'SUPER': 475000,   # Super
    'SUPRP': 475000,   # Super+
    'ISTMW': 525000,   # Istimewa
    'STMWP': 525000,   # Istimewa+
}

# Paket yang tidak dimasak per ekor (daging mentah / nampan tambahan).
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


def seed_cooking_price(apps, schema_editor):
    GoatType = apps.get_model('apps', 'GoatType')
    Package = apps.get_model('apps', 'Package')
    OrderPackage = apps.get_model('apps', 'OrderPackage')

    for goat_type_id, price in GOAT_TYPE_COOKING_PRICE.items():
        GoatType.objects.filter(goat_type_id=goat_type_id, cooking_price=0).update(cooking_price=price)

    prices = dict(GoatType.objects.values_list('goat_type_id', 'cooking_price'))
    for package in Package.objects.filter(cooking_price=0, quantity__gt=0):
        price = package_cooking_price(package, prices)
        if price:
            Package.objects.filter(pk=package.pk).update(cooking_price=price)

    # Pesanan yang sudah ada mengambil biaya masak paket saat ini.
    OrderPackage.objects.filter(cooking_price__isnull=True).update(
        cooking_price=Subquery(
            Package.objects.filter(pk=OuterRef('package_id')).values('cooking_price')[:1]
        )
    )


class Migration(migrations.Migration):

    dependencies = [
        ('apps', '0015_add_sales_report_menu'),
    ]

    operations = [
        migrations.AddField(
            model_name='goattype',
            name='cooking_price',
            field=models.DecimalField(decimal_places=0, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name='package',
            name='cooking_price',
            field=models.DecimalField(decimal_places=0, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name='orderpackage',
            name='cooking_price',
            field=models.DecimalField(blank=True, decimal_places=0, max_digits=12, null=True),
        ),
        migrations.RunPython(seed_cooking_price, migrations.RunPython.noop),
    ]
