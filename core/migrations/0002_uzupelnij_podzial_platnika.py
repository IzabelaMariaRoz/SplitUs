from decimal import Decimal

from django.db import migrations


def uzupelnij_udzial_platnika(apps, schema_editor):
    """Uzupełnia brakujący rekord PodzialWydatku dla płatnika w starszych wydatkach."""
    Wydatek = apps.get_model("core", "Wydatek")
    PodzialWydatku = apps.get_model("core", "PodzialWydatku")

    for wydatek in Wydatek.objects.all():
        podzialy = list(PodzialWydatku.objects.filter(wydatek_id=wydatek.pk))
        if any(p.uzytkownik_id == wydatek.platnik_id for p in podzialy):
            continue

        suma_podzialu = sum(
            (Decimal(str(p.kwota_do_oddania)) for p in podzialy),
            Decimal("0.00"),
        )
        brakujacy = Decimal(str(wydatek.kwota)) - suma_podzialu
        if brakujacy > Decimal("0.00"):
            PodzialWydatku.objects.create(
                wydatek_id=wydatek.pk,
                uzytkownik_id=wydatek.platnik_id,
                kwota_do_oddania=brakujacy,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(uzupelnij_udzial_platnika, migrations.RunPython.noop),
    ]
