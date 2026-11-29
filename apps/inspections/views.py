from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.permissions import role_required
from apps.complaints.models import Complaint

from .forms import (
    InspectionForm,
    WorkerAssignmentForm,
    WorkReviewForm,
    WorkSubmissionForm,
)
from .models import Inspection, WorkAssignment, WorkSubmission


def inspector_assigned_complaints(user):
    """
    Complaints actively assigned to this Inspector.

    Every inspector view resolves complaints through this
    queryset, so a complaint assigned to a different Inspector
    (or belonging to a different department) cannot be reached
    by editing the complaint id in the URL.
    """

    if not user.department:
        return Complaint.objects.none()

    return Complaint.objects.filter(
        assignments__inspector=user,
        assignments__is_active=True,
    ).filter(
        Q(department=user.department)
        | Q(department__isnull=True, category__department=user.department),
    ).distinct()


@login_required
@role_required("Inspector")
def inspector_complaints_view(request):

    assigned_complaints = inspector_assigned_complaints(
        request.user
    )

    pending_complaints = assigned_complaints.filter(
        status=Complaint.Status.ASSIGNED,
    ).order_by("-created_at")

    inspected_complaints = assigned_complaints.filter(
        status__in=[
            Complaint.Status.INSPECTOR_CONTINUED,
            Complaint.Status.INSPECTOR_REJECTED,
            Complaint.Status.WORK_ORDER,
            Complaint.Status.COMPLETED,
            Complaint.Status.REWORK,
            Complaint.Status.FINAL_INSPECTION,
        ],
    ).order_by("-created_at")

    return render(
        request,
        "inspections/inspector_complaints.html",
        {
            "pending_complaints": pending_complaints,
            "inspected_complaints": inspected_complaints,
        },
    )


@login_required
@role_required("Inspector")
def inspector_complaint_detail_view(
    request,
    complaint_id,
):

    complaint = get_object_or_404(
        inspector_assigned_complaints(request.user),
        id=complaint_id,
    )

    return render(
        request,
        "inspections/inspector_complaint_detail.html",
        {
            "complaint": complaint,
            "worker_assignment": complaint.active_worker_assignment,
            "latest_work_submission": (
                complaint.active_worker_assignment.submissions.first()
                if complaint.active_worker_assignment
                else None
            ),
            "can_inspect": (
                complaint.status
                == Complaint.Status.ASSIGNED
            ),
            "can_assign_worker": (
                complaint.status
                == Complaint.Status.INSPECTOR_CONTINUED
                and complaint.active_worker_assignment is None
            ),
        },
    )


@login_required
@role_required("Inspector")
def perform_inspection_view(
    request,
    complaint_id,
):

    complaint = get_object_or_404(
        inspector_assigned_complaints(request.user),
        id=complaint_id,
        status=Complaint.Status.ASSIGNED,
    )

    if request.method == "POST":

        form = InspectionForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():

            inspection = form.save(
                commit=False
            )

            inspection.complaint = complaint
            inspection.inspector = request.user

            if (
                inspection.result
                == Inspection.Result.CONTINUE
            ):

                complaint.status = (
                    Complaint.Status.INSPECTOR_CONTINUED
                )

                message = (
                    "Inspection completed. "
                    "Complaint has been continued."
                )

            else:

                complaint.status = (
                    Complaint.Status.INSPECTOR_REJECTED
                )

                message = (
                    "Inspection completed. "
                    "Complaint has been rejected."
                )

            with transaction.atomic():

                inspection.save()
                complaint.save()

            messages.success(
                request,
                message,
            )

            return redirect(
                "inspections:inspector_complaints"
            )

    else:

        form = InspectionForm()

    return render(
        request,
        "inspections/perform_inspection.html",
        {
            "complaint": complaint,
            "form": form,
        },
    )


@login_required
@role_required("Inspector")
def assign_worker_view(request, complaint_id):
    complaint = get_object_or_404(
        inspector_assigned_complaints(request.user),
        id=complaint_id,
        status=Complaint.Status.INSPECTOR_CONTINUED,
    )

    if complaint.active_worker_assignment:
        messages.info(
            request,
            "A Worker is already assigned to this complaint.",
        )
        return redirect(
            "inspections:inspector_complaint_detail",
            complaint_id=complaint.id,
        )

    if request.method == "POST":
        form = WorkerAssignmentForm(
            request.POST,
            complaint=complaint,
        )

        if form.is_valid():
            worker = form.cleaned_data["worker"]

            with transaction.atomic():
                assignment = WorkAssignment.objects.create(
                    complaint=complaint,
                    inspector=request.user,
                    worker=worker,
                    assigned_by=request.user,
                )
                complaint.status = Complaint.Status.WORK_ORDER
                complaint.save()

            messages.success(
                request,
                f"Complaint #{complaint.id} assigned to {worker.username}.",
            )
            return redirect(
                "inspections:inspector_complaint_detail",
                complaint_id=complaint.id,
            )
    else:
        form = WorkerAssignmentForm(complaint=complaint)

    return render(
        request,
        "inspections/assign_worker.html",
        {
            "complaint": complaint,
            "form": form,
        },
    )


def worker_assigned_complaints(user):
    if not user.department:
        return Complaint.objects.none()

    return Complaint.objects.filter(
        worker_assignments__worker=user,
        worker_assignments__is_active=True,
    ).filter(
        Q(department=user.department)
        | Q(
            department__isnull=True,
            category__department=user.department,
        ),
    ).filter(
        status__in=[
            Complaint.Status.WORK_ORDER,
            Complaint.Status.COMPLETED,
            Complaint.Status.REWORK,
        ],
    ).distinct()


@login_required
@role_required("Worker")
def worker_tasks_view(request):
    complaints = worker_assigned_complaints(request.user).order_by(
        "-updated_at"
    )

    return render(
        request,
        "inspections/worker_tasks.html",
        {"complaints": complaints},
    )


@login_required
@role_required("Worker")
def worker_task_detail_view(request, complaint_id):
    complaint = get_object_or_404(
        worker_assigned_complaints(request.user),
        id=complaint_id,
    )
    assignment = complaint.active_worker_assignment

    return render(
        request,
        "inspections/worker_task_detail.html",
        {
            "complaint": complaint,
            "assignment": assignment,
            "latest_submission": assignment.submissions.first(),
        },
    )


@login_required
@role_required("Worker")
def submit_work_view(request, complaint_id):
    complaint = get_object_or_404(
        worker_assigned_complaints(request.user),
        id=complaint_id,
    )
    assignment = complaint.active_worker_assignment

    if complaint.status == Complaint.Status.COMPLETED:
        messages.info(
            request,
            "Your submission is waiting for Inspector review.",
        )
        return redirect(
            "inspections:worker_task_detail",
            complaint_id=complaint.id,
        )

    if request.method == "POST":
        form = WorkSubmissionForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():
            with transaction.atomic():
                submission = form.save(commit=False)
                submission.assignment = assignment
                submission.save()

                complaint.status = Complaint.Status.COMPLETED
                complaint.save()

            messages.success(
                request,
                "Your work report and evidence were sent to the Inspector.",
            )
            return redirect(
                "inspections:worker_task_detail",
                complaint_id=complaint.id,
            )
    else:
        form = WorkSubmissionForm()

    return render(
        request,
        "inspections/submit_work.html",
        {
            "complaint": complaint,
            "assignment": assignment,
            "form": form,
            "latest_submission": assignment.submissions.first(),
        },
    )


@login_required
@role_required("Inspector")
def review_work_view(request, complaint_id):
    complaint = get_object_or_404(
        inspector_assigned_complaints(request.user),
        id=complaint_id,
        status=Complaint.Status.COMPLETED,
    )
    assignment = get_object_or_404(
        WorkAssignment,
        complaint=complaint,
        inspector=request.user,
        is_active=True,
    )
    submission = get_object_or_404(
        assignment.submissions,
        status=WorkSubmission.Status.SUBMITTED,
    )

    if request.method == "POST":
        form = WorkReviewForm(request.POST)

        if form.is_valid():
            decision = form.cleaned_data["decision"]
            submission.inspector_feedback = form.cleaned_data[
                "inspector_feedback"
            ]
            submission.reviewed_by = request.user
            submission.reviewed_at = timezone.now()

            with transaction.atomic():
                if decision == "approve":
                    submission.status = WorkSubmission.Status.APPROVED
                    complaint.status = Complaint.Status.FINAL_INSPECTION
                    message = (
                        "Work approved and sent to the Supervisor "
                        "for final review."
                    )
                else:
                    submission.status = (
                        WorkSubmission.Status.REWORK_REQUESTED
                    )
                    complaint.status = Complaint.Status.REWORK
                    message = "Work returned to the Worker for rework."

                submission.save()
                complaint.save()

            messages.success(request, message)
            return redirect(
                "inspections:inspector_complaint_detail",
                complaint_id=complaint.id,
            )
    else:
        form = WorkReviewForm()

    return render(
        request,
        "inspections/review_work.html",
        {
            "complaint": complaint,
            "assignment": assignment,
            "submission": submission,
            "form": form,
        },
    )