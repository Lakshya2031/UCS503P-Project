from django.db import migrations, models
import django.db.models.deletion


def copy_category_departments(apps, schema_editor):
    Complaint = apps.get_model("complaints", "Complaint")

    for complaint in Complaint.objects.filter(
        department__isnull=True,
        category__isnull=False,
    ).select_related("category"):
        complaint.department_id = complaint.category.department_id
        complaint.save(update_fields=["department"])


class Migration(migrations.Migration):

    dependencies = [
        ("complaints", "0003_alter_complaintassignment_options_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="complaint",
            name="department",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="complaints",
                to="complaints.department",
            ),
        ),
        migrations.RunPython(
            copy_category_departments,
            migrations.RunPython.noop,
        ),
    ]
