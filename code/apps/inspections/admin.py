from django.contrib import admin

from .models import Inspection, WorkAssignment, WorkSubmission


@admin.register(Inspection)
class InspectionAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "complaint",
        "inspector",
        "result",
        "created_at",
    )

    list_filter = (
        "result",
        "created_at",
    )

    search_fields = (
        "complaint__description",
        "inspector__username",
        "remarks",
    )


@admin.register(WorkAssignment)
class WorkAssignmentAdmin(admin.ModelAdmin):

    list_display = (
        "complaint",
        "worker",
        "inspector",
        "assigned_by",
        "assigned_at",
        "is_active",
    )

    list_filter = (
        "is_active",
        "worker__department",
    )


@admin.register(WorkSubmission)
class WorkSubmissionAdmin(admin.ModelAdmin):

    list_display = (
        "assignment",
        "status",
        "reviewed_by",
        "created_at",
        "reviewed_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "report",
        "inspector_feedback",
        "assignment__worker__username",
        "assignment__complaint__description",
    )