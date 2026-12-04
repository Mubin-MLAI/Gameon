from django.db import migrations, models


GROUND_MAPPINGS = [
    (
        "Football Arena",
        "Football (6v6)",
        "football",
        "football_6v6",
        ["football_6v6"],
    ),
    (
        "Cricket Ground",
        "Box Cricket (10v10) & Football (9v9)",
        "cricket",
        "box_cricket_10v10",
        ["box_cricket_10v10", "football_9v9"],
    ),
    (
        "Cricket Nets",
        "Mini Box Cricket (1) and Nets (3)",
        "nets",
        "mini_box_cricket_1",
        ["mini_box_cricket_1", "nets_3"],
    ),
]

SPORT_CHOICES = [
    ("football_6v6", "Football (6v6)"),
    ("box_cricket_10v10", "Box Cricket (10v10)"),
    ("football_9v9", "Football (9v9)"),
    ("mini_box_cricket_1", "Mini Box Cricket (1)"),
    ("nets_3", "Nets (3)"),
    ("football", "Football"),
    ("cricket", "Cricket"),
    ("nets", "Cricket nets"),
    ("other", "Other"),
]


def migrate_ground_sports(apps, schema_editor):
    Facility = apps.get_model("core", "Facility")
    Booking = apps.get_model("core", "Booking")
    database = schema_editor.connection.alias

    mapped_facility_ids = set()
    for old_name, new_name, old_sport, new_sport, available_sports in GROUND_MAPPINGS:
        facilities = Facility.objects.using(database).filter(name=old_name)
        facility_ids = list(facilities.values_list("pk", flat=True))
        facilities.update(
            name=new_name,
            sport=new_sport,
            available_sports=available_sports,
        )
        Booking.objects.using(database).filter(facility_id__in=facility_ids).update(sport=new_sport)
        mapped_facility_ids.update(facility_ids)

    for facility in Facility.objects.using(database).exclude(pk__in=mapped_facility_ids).iterator():
        facility.available_sports = [facility.sport] if facility.sport else []
        facility.save(update_fields=["available_sports"], using=database)
        Booking.objects.using(database).filter(facility_id=facility.pk, sport="").update(sport=facility.sport)


def reverse_ground_sports(apps, schema_editor):
    Facility = apps.get_model("core", "Facility")
    Booking = apps.get_model("core", "Booking")
    database = schema_editor.connection.alias

    for old_name, new_name, old_sport, new_sport, _available_sports in GROUND_MAPPINGS:
        facilities = Facility.objects.using(database).filter(name=new_name)
        facility_ids = list(facilities.values_list("pk", flat=True))
        facilities.update(name=old_name, sport=old_sport, available_sports=[old_sport])
        Booking.objects.using(database).filter(facility_id__in=facility_ids).update(sport=old_sport)

    for facility in Facility.objects.using(database).exclude(
        name__in=[mapping[0] for mapping in GROUND_MAPPINGS]
    ).iterator():
        facility.available_sports = []
        facility.save(update_fields=["available_sports"], using=database)
        Booking.objects.using(database).filter(facility_id=facility.pk).update(sport="")


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0008_paymentorder_is_balance_payment"),
    ]

    operations = [
        migrations.AddField(
            model_name="facility",
            name="available_sports",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="booking",
            name="sport",
            field=models.CharField(blank=True, choices=SPORT_CHOICES, max_length=20),
        ),
        migrations.AlterField(
            model_name="facility",
            name="sport",
            field=models.CharField(choices=SPORT_CHOICES, max_length=20),
        ),
        migrations.RunPython(migrate_ground_sports, reverse_ground_sports),
    ]
