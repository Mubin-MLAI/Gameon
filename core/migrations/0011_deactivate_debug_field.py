from django.db import migrations


def deactivate_debug_field(apps, schema_editor):
    Facility = apps.get_model("core", "Facility")
    Facility.objects.using(schema_editor.connection.alias).filter(name="Debug Field").update(is_active=False)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0010_set_legacy_net_bookings_to_nets"),
    ]

    operations = [
        migrations.RunPython(deactivate_debug_field, migrations.RunPython.noop),
    ]
