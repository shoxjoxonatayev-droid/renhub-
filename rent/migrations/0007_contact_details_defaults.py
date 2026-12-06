from django.db import migrations, models


def update_contact_details(apps, schema_editor):
    SiteSettings = apps.get_model("rent", "SiteSettings")
    SiteSettings.objects.all().update(
        phone="+998 90 434 33 35",
        telegram="otoboyev_sh",
        instagram="otoboyev_sh",
        address="Xorazm viloyati, Xiva shahri",
        work_hours="8:00 dan 23:00 gacha",
    )


class Migration(migrations.Migration):

    dependencies = [
        ("rent", "0006_client_sitesettings_address_sitesettings_cars_banner_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="sitesettings",
            name="phone",
            field=models.CharField(
                blank=True,
                default="+998 90 434 33 35",
                max_length=30,
                verbose_name="Telefon",
            ),
        ),
        migrations.AlterField(
            model_name="sitesettings",
            name="telegram",
            field=models.CharField(
                blank=True,
                default="otoboyev_sh",
                max_length=60,
                verbose_name="Telegram",
            ),
        ),
        migrations.AlterField(
            model_name="sitesettings",
            name="instagram",
            field=models.CharField(
                blank=True,
                default="otoboyev_sh",
                max_length=120,
                verbose_name="Instagram",
            ),
        ),
        migrations.AlterField(
            model_name="sitesettings",
            name="address",
            field=models.CharField(
                blank=True,
                default="Xorazm viloyati, Xiva shahri",
                max_length=200,
                verbose_name="Manzil",
            ),
        ),
        migrations.AlterField(
            model_name="sitesettings",
            name="work_hours",
            field=models.CharField(
                blank=True,
                default="8:00 dan 23:00 gacha",
                max_length=120,
                verbose_name="Ish vaqti",
            ),
        ),
        migrations.RunPython(update_contact_details, migrations.RunPython.noop),
    ]
