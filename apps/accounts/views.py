from datetime import datetime, timedelta

from django.contrib import messages
from django.contrib.auth import login, logout
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.accounts.permissions import role_required
from apps.complaints.models import Complaint

from .forms import (
    LoginForm,
    ProfileForm,
    RegisterForm,
)
from .models import Role


def register_view(request):
    """
    Register a new citizen account.
    """

    if request.user.is_authenticated:
        return redirect(
            "accounts:dashboard"
        )

    if request.method == "POST":

        form = RegisterForm(
            request.POST
        )

        if form.is_valid():

            user = form.save(
                commit=False
            )

            citizen_role = Role.objects.get(
                name="Citizen"
            )

            user.role = citizen_role

            user.save()

            messages.success(
                request,
                "Account created successfully.",
            )

            return redirect(
                "accounts:login"
            )

    else:

        form = RegisterForm()

    return render(
        request,
        "accounts/register.html",
        {
            "form": form,
        },
    )


def login_view(request):
    """
    Authenticate an existing user.
    """

    if request.user.is_authenticated:
        return redirect(
            "accounts:dashboard"
        )

    if request.method == "POST":

        form = LoginForm(
            request,
            data=request.POST,
        )

        if form.is_valid():

            user = form.get_user()

            login(
                request,
                user,
            )

            return redirect(
                "accounts:dashboard"
            )

    else:

        form = LoginForm()

    return render(
        request,
        "accounts/login.html",
        {
            "form": form,
        },
    )


@login_required
def logout_view(request):
    """
    Logout the current user.
    """

    logout(request)

    messages.success(
        request,
        "You have been logged out.",
    )

    return redirect(
        "accounts:login"
    )


@login_required
def dashboard_view(request):
    """
    Display dashboard according to user role.
    """

    role = request.user.role_name

    role_dashboards = {
        "citizen": "Citizen",
        "supervisor": "Supervisor",
        "worker": "Worker",
        "technician": "Technician",
        "inspector": "Inspector",
        "administrator": "Administrator",
    }

    dashboard_type = role_dashboards.get(
        role,
        "User",
    )

    return render(
        request,
        "accounts/dashboard.html",
        {
            "dashboard_type": dashboard_type,
            "is_central_supervisor": (
                request.user.username
                == settings.CENTRAL_SUPERVISOR_USERNAME
            ),
        },
    )


@login_required
@role_required("Administrator")
def analytics_view(request):
    today = timezone.localdate()
    current_month = today.replace(day=1)
    months = []

    for _ in range(4):
        current_month = (
            current_month - timedelta(days=1)
        ).replace(day=1)

    for _ in range(5):
        if current_month.month == 12:
            next_month = current_month.replace(
                year=current_month.year + 1,
                month=1,
            )
        else:
            next_month = current_month.replace(
                month=current_month.month + 1,
            )

        start = timezone.make_aware(
            datetime.combine(current_month, datetime.min.time())
        )
        end = timezone.make_aware(
            datetime.combine(next_month, datetime.min.time())
        )
        months.append(
            {
                "label": current_month.strftime("%b %Y"),
                "received": Complaint.objects.filter(
                    created_at__gte=start,
                    created_at__lt=end,
                ).count(),
                "resolved": Complaint.objects.filter(
                    resolved_at__gte=start,
                    resolved_at__lt=end,
                ).count(),
            }
        )
        current_month = next_month

    maximum_monthly_count = max(
        (
            max(month["received"], month["resolved"])
            for month in months
        ),
        default=0,
    )
    for month in months:
        month["received_height"] = (
            round(month["received"] / maximum_monthly_count * 100)
            if maximum_monthly_count
            else 0
        )
        month["resolved_height"] = (
            round(month["resolved"] / maximum_monthly_count * 100)
            if maximum_monthly_count
            else 0
        )

    counts_by_status = {
        row["status"]: row["total"]
        for row in Complaint.objects.values("status").annotate(
            total=Count("id")
        )
    }
    status_counts = [
        {
            "label": label,
            "count": counts_by_status.get(value, 0),
        }
        for value, label in Complaint.Status.choices
    ]
    maximum_status_count = max(
        (item["count"] for item in status_counts),
        default=0,
    )
    for item in status_counts:
        item["width"] = (
            round(item["count"] / maximum_status_count * 100)
            if maximum_status_count
            else 0
        )

    total_complaints = Complaint.objects.count()
    resolved_complaints = Complaint.objects.filter(
        status=Complaint.Status.CLOSED,
    ).count()

    return render(
        request,
        "accounts/analytics.html",
        {
            "months": months,
            "status_counts": status_counts,
            "total_complaints": total_complaints,
            "resolved_complaints": resolved_complaints,
            "open_complaints": total_complaints - resolved_complaints,
        },
    )


@login_required
def profile_view(request):
    """
    Display and update the current user's profile.
    """

    if request.method == "POST":

        form = ProfileForm(
            request.POST,
            instance=request.user,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Profile updated successfully.",
            )

            return redirect(
                "accounts:profile"
            )

    else:

        form = ProfileForm(
            instance=request.user
        )

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
        },
    )