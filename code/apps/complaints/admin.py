from django.contrib import admin

from .models import (
    Category,
    Complaint,
    ComplaintAssignment,
    Department,
    Location,
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "department",
    )


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "address",
        "latitude",
        "longitude",
    )


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "citizen",
        "category",
        "department",
        "status",
        "priority",
        "created_at",
    )

    list_filter = (
        "status",
        "priority",
        "department",
    )

    search_fields = (
        "description",
        "citizen__username",
    )


@admin.register(ComplaintAssignment)
class ComplaintAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "complaint",
        "inspector",
        "assigned_by",
        "assigned_at",
        "is_active",
    )

    list_filter = (
        "is_active",
        "inspector",
    )

    search_fields = (
        "complaint__description",
        "inspector__username",
    )