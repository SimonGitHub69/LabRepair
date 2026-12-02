from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0039_negozio_sede_operativa"),
    ]

    operations = [
        migrations.AddField(
            model_name="configurazioneprogramma",
            name="password_elimina_riparazione",
            field=models.CharField(
                blank=True,
                help_text=(
                    "Richiesta per eliminare una riparazione. "
                    "Salvata come hash, non in chiaro."
                ),
                max_length=256,
                verbose_name="Password eliminazione riparazione",
            ),
        ),
    ]
