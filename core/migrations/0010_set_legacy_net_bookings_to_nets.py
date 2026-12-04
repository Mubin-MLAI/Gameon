from django.db import migrations


FACILITY_NAME = "Mini Box Cricket (1) and Nets (3)"
MINI_BOX_CRICKET = "mini_box_cricket_1"
NETS = "nets_3"


def set_legacy_net_bookings(apps, schema_editor):
    Facility = apps.get_model("core", "Facility")
    Booking = apps.get_model("core", "Booking")
    database = schema_editor.connection.alias
    facility_ids = Facility.objects.using(database).filter(name=FACILITY_NAME).values_list("pk", flat=True)
    Booking.objects.using(database).filter(
        facility_id__in=facility_ids,
        sport=MINI_BOX_CRICKET,
    ).update(sport=NETS)


def reverse_legacy_net_bookings(apps, schema_editor):
    Facility = apps.get_model("core", "Facility")
    Booking = apps.get_model("core", "Booking")
    database = schema_editor.connection.alias
    facility_ids = Facility.objects.using(database).filter(name=FACILITY_NAME).values_list("pk", flat=True)
    Booking.objects.using(database).filter(
        facility_id__in=facility_ids,
        sport=NETS,
    ).update(sport=MINI_BOX_CRICKET)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0009_facility_available_sports_booking_sport"),
    ]

    operations = [
        migrations.RunPython(set_legacy_net_bookings, reverse_legacy_net_bookings),
    ]
