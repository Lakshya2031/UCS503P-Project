from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json

from apps.inspections.models import WorkAssignment, WorkSubmission

from .forms import (
    ComplaintForm,
    InspectorAssignmentForm,
    SupervisorResolutionForm,
    SupervisorReviewForm,
)
from .models import Complaint, ComplaintAssignment, Location

from apps.accounts.permissions import central_supervisor_required


def supervisor_complaints(user):
    """Complaints available to a supervisor for routing."""

    return Complaint.objects.all()


@login_required
def report_issue_view(request):
    """
    Allow a citizen to report a new infrastructure issue.
    """

    if request.method == "POST":

        form = ComplaintForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():

            location = Location.objects.create(
                address=form.cleaned_data["address"],
                latitude=form.cleaned_data["latitude"],
                longitude=form.cleaned_data["longitude"],
            )

            complaint = form.save(
                commit=False
            )

            complaint.citizen = request.user
            complaint.location = location

            complaint.save()

            messages.success(
                request,
                "Your issue has been reported successfully.",
            )

            return redirect(
                "complaints:my_complaints"
            )

    else:

        form = ComplaintForm()

    return render(
        request,
        "complaints/report_issue.html",
        {
            "form": form,
        },
    )


@login_required
def reverse_geocode_view(request):
    """Return a readable address for browser-provided coordinates."""

    try:
        latitude = float(request.GET.get("lat", ""))
        longitude = float(request.GET.get("lon", ""))
    except (TypeError, ValueError):
        return JsonResponse(
            {"error": "A valid latitude and longitude are required."},
            status=400,
        )

    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return JsonResponse(
            {"error": "Coordinates are outside valid ranges."},
            status=400,
        )

    query = urlencode(
        {
            "format": "jsonv2",
            "lat": latitude,
            "lon": longitude,
            "accept-language": "en",
        }
    )
    url = f"https://nominatim.openstreetmap.org/reverse?{query}"

    try:
        api_request = Request(
            url,
            headers={
                "User-Agent": "PublicInfrastructurePortal/1.0",
                "Accept": "application/json",
            },
        )
        with urlopen(api_request, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError):
        return JsonResponse(
            {"error": "The address lookup service is unavailable."},
            status=502,
        )

    address = data.get("display_name", "").strip()
    if not address:
        address = f"{latitude:.6f}, {longitude:.6f}"

    return JsonResponse({"address": address})


@login_required
def my_complaints_view(request):
    """
    Display complaints reported by the currently
    logged-in citizen.
    """

    active_assignments = WorkAssignment.objects.filter(
        is_active=True,
    ).prefetch_related(
        Prefetch(
            "submissions",
            queryset=WorkSubmission.objects.filter(
                status=WorkSubmission.Status.APPROVED,
            ),
            to_attr="approved_submissions",
        ),
    )

    complaints = list(
        Complaint.objects.filter(
            citizen=request.user,
        ).order_by(
            "-created_at",
        ).prefetch_related(
            Prefetch(
                "worker_assignments",
                queryset=active_assignments,
                to_attr="active_worker_assignments",
            ),
        )
    )

    for complaint in complaints:
        assignments = complaint.active_worker_assignments
        complaint.approved_work_submission = (
            assignments[0].approved_submissions[0]
            if assignments and assignments[0].approved_submissions
            else None
        )

    return render(
        request,
        "complaints/my_complaints.html",
        {
            "complaints": complaints,
        },
    )

@login_required
@central_supervisor_required
def supervisor_complaints_view(request):

    complaints = supervisor_complaints(request.user).filter(
        status=Complaint.Status.SUBMITTED,
    ).order_by("-created_at")

    return render(
        request,
        "complaints/supervisor_complaints.html",
        {"complaints": complaints},
    )


@login_required
@central_supervisor_required
def supervisor_pending_assignment_view(request):
    """
    Reviewed complaints waiting for manual Inspector assignment.
    """

    pending_complaints = supervisor_complaints(request.user).filter(
        status=Complaint.Status.SENT_TO_INSPECTOR,
    ).order_by("-created_at")

    assigned_complaints = supervisor_complaints(request.user).filter(
        status=Complaint.Status.ASSIGNED,
    ).order_by("-created_at")

    final_review_complaints = supervisor_complaints(request.user).filter(
        status=Complaint.Status.FINAL_INSPECTION,
    ).order_by("-updated_at")

    return render(
        request,
        "complaints/supervisor_pending_assignment.html",
        {
            "pending_complaints": pending_complaints,
            "assigned_complaints": assigned_complaints,
            "final_review_complaints": final_review_complaints,
        },
    )

@login_required
@central_supervisor_required
def supervisor_complaint_detail_view(request, complaint_id):

    complaint = get_object_or_404(
        supervisor_complaints(request.user),
        id=complaint_id,
    )

    return render(
        request,
        "complaints/supervisor_complaint_detail.html",
        {
            "complaint": complaint,
            "worker_assignment": complaint.active_worker_assignment,
            "latest_work_submission": (
                complaint.active_worker_assignment.submissions.first()
                if complaint.active_worker_assignment
                else None
            ),
        },
    )

@login_required
@central_supervisor_required
def supervisor_complaint_review_view(request, complaint_id):

    complaint = get_object_or_404(
        supervisor_complaints(request.user),
        id=complaint_id,
    )

    if request.method == "POST":

        form = SupervisorReviewForm(
            request.POST,
            instance=complaint,
        )

        if form.is_valid():

            complaint = form.save(commit=False)

            decision = form.cleaned_data["decision"]
            complaint.department = form.cleaned_data["department"]

            if decision == "continue":

                complaint.status = (
                    Complaint.Status.SENT_TO_INSPECTOR
                )

                message = (
                    "Complaint has been forwarded "
                    "to the Inspector."
                )

            else:

                complaint.status = (
                    Complaint.Status.INSPECTOR_REJECTED
                )

                message = (
                    "Complaint has been rejected."
                )

            complaint.save()

            messages.success(
                request,
                message,
            )

            return redirect(
                "complaints:supervisor_complaint_detail",
                complaint_id=complaint.id,
            )

    else:

        form = SupervisorReviewForm(
            instance=complaint,
        )

    return render(
        request,
        "complaints/supervisor_review.html",
        {
            "complaint": complaint,
            "form": form,
        },
    )


@login_required
@central_supervisor_required
def supervisor_assign_inspector_view(request, complaint_id):
    """
    Let a Supervisor manually assign (or reassign) a complaint
    to an Inspector from the department selected during review.

    Reassignment keeps the full history: the previous
    assignment is marked inactive instead of being deleted.
    """

    complaint = get_object_or_404(
        supervisor_complaints(request.user),
        id=complaint_id,
    )

    assignable_statuses = (
        Complaint.Status.SENT_TO_INSPECTOR,
        Complaint.Status.ASSIGNED,
    )

    if complaint.status not in assignable_statuses:

        messages.error(
            request,
            "This complaint is not awaiting "
            "Inspector assignment.",
        )

        return redirect(
            "complaints:supervisor_complaint_detail",
            complaint_id=complaint.id,
        )

    if not complaint.department and not complaint.category:
        messages.error(
            request,
            "Select a department during complaint review before "
            "assigning an Inspector.",
        )

        return redirect(
            "complaints:supervisor_complaint_review",
            complaint_id=complaint.id,
        )

    if request.method == "POST":

        form = InspectorAssignmentForm(
            request.POST,
            complaint=complaint,
        )

        if form.is_valid():

            inspector = form.cleaned_data["inspector"]

            current_assignment = complaint.active_assignment

            if (
                current_assignment
                and current_assignment.inspector_id == inspector.id
                and complaint.status == Complaint.Status.ASSIGNED
            ):

                messages.info(
                    request,
                    f"Complaint #{complaint.id} is already "
                    f"assigned to {inspector.username}.",
                )

                return redirect(
                    "complaints:supervisor_complaint_detail",
                    complaint_id=complaint.id,
                )

            with transaction.atomic():

                complaint.assignments.filter(
                    is_active=True
                ).update(
                    is_active=False
                )

                ComplaintAssignment.objects.create(
                    complaint=complaint,
                    inspector=inspector,
                    assigned_by=request.user,
                )

                complaint.status = Complaint.Status.ASSIGNED

                complaint.save()

            if current_assignment:

                message = (
                    f"Complaint #{complaint.id} has been "
                    f"reassigned to {inspector.username}."
                )

            else:

                message = (
                    f"Complaint #{complaint.id} has been "
                    f"assigned to {inspector.username}."
                )

            messages.success(
                request,
                message,
            )

            return redirect(
                "complaints:supervisor_complaint_detail",
                complaint_id=complaint.id,
            )

    else:

        form = InspectorAssignmentForm(
            complaint=complaint,
        )

    return render(
        request,
        "complaints/supervisor_assign_inspector.html",
        {
            "complaint": complaint,
            "form": form,
            "assignment_history": complaint.assignments.all(),
        },
    )


@login_required
@central_supervisor_required
def supervisor_close_complaint_view(request, complaint_id):
    complaint = get_object_or_404(
        supervisor_complaints(request.user),
        id=complaint_id,
        status=Complaint.Status.FINAL_INSPECTION,
    )

    if request.method == "POST":
        form = SupervisorResolutionForm(
            request.POST,
            instance=complaint,
        )

        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.status = Complaint.Status.CLOSED
            complaint.resolved_at = timezone.now()
            complaint.save()

            messages.success(
                request,
                f"Complaint #{complaint.id} has been resolved and closed.",
            )

            return redirect(
                "complaints:supervisor_complaint_detail",
                complaint_id=complaint.id,
            )
    else:
        form = SupervisorResolutionForm(instance=complaint)

    worker_assignment = complaint.active_worker_assignment
    latest_work_submission = (
        worker_assignment.submissions.first()
        if worker_assignment
        else None
    )

    return render(
        request,
        "complaints/supervisor_close_complaint.html",
        {
            "complaint": complaint,
            "form": form,
            "latest_work_submission": latest_work_submission,
        },
    )