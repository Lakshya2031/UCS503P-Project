from django.conf import settings
from django.db import models

from apps.complaints.models import Complaint


class Inspection(models.Model):

    class Result(models.TextChoices):
        CONTINUE = "continue", "Continue"
        REJECT = "reject", "Reject"

    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name="inspections",
    )

    inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="inspections",
    )

    result = models.CharField(
        max_length=20,
        choices=Result.choices,
    )

    remarks = models.TextField()

    evidence = models.FileField(
        upload_to="inspections/",
        blank=True,
        null=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"Inspection #{self.pk} - Complaint #{self.complaint.pk}"


class WorkAssignment(models.Model):

    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name="worker_assignments",
    )

    inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="work_assignments",
    )

    worker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="assigned_work",
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="work_assignments_made",
    )

    assigned_at = models.DateTimeField(
        auto_now_add=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    class Meta:
        ordering = ["-assigned_at"]

    def __str__(self):
        return (
            f"Complaint #{self.complaint_id} "
            f"→ {self.worker.username}"
        )


class WorkSubmission(models.Model):

    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        REWORK_REQUESTED = "rework_requested", "Rework Requested"
        APPROVED = "approved", "Approved"

    assignment = models.ForeignKey(
        WorkAssignment,
        on_delete=models.CASCADE,
        related_name="submissions",
    )

    report = models.TextField()

    evidence = models.FileField(
        upload_to="work_submissions/",
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.SUBMITTED,
    )

    inspector_feedback = models.TextField(
        blank=True,
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reviewed_work_submissions",
        null=True,
        blank=True,
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"Work submission #{self.pk} "
            f"for complaint #{self.assignment.complaint_id}"
        )