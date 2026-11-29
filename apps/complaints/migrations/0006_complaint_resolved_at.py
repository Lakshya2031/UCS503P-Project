from django.db import migrations, models
from django.db.models import F


def backfill_resolved_at(apps, schema_editor):
    Complaint = apps.get_model("complaints", "Complaint")
    Complaint.objects.filter(
        status="closed",
        resolved_at__isnull=True,
    ).update(resolved_at=F("updated_at"))


class Migration(migrations.Migration):

    dependencies = [
        ("complaints", "0005_complaint_resolution_message"),
    ]

    operations = [
        migrations.AddField(
            model_name="complaint",
            name="resolved_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(
            backfill_resolved_at,
            migrations.RunPython.noop,
        ),
    ]
