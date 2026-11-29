from django.urls import path

from . import views


app_name = "inspections"


urlpatterns = [

    path(
        "complaints/",
        views.inspector_complaints_view,
        name="inspector_complaints",
    ),

    path(
        "complaints/<int:complaint_id>/",
        views.inspector_complaint_detail_view,
        name="inspector_complaint_detail",
    ),

    path(
        "complaints/<int:complaint_id>/inspect/",
        views.perform_inspection_view,
        name="perform_inspection",
    ),
    path(
        "complaints/<int:complaint_id>/assign-worker/",
        views.assign_worker_view,
        name="assign_worker",
    ),
    path(
        "complaints/<int:complaint_id>/review-work/",
        views.review_work_view,
        name="review_work",
    ),
    path(
        "worker/tasks/",
        views.worker_tasks_view,
        name="worker_tasks",
    ),
    path(
        "worker/tasks/<int:complaint_id>/",
        views.worker_task_detail_view,
        name="worker_task_detail",
    ),
    path(
        "worker/tasks/<int:complaint_id>/submit/",
        views.submit_work_view,
        name="submit_work",
    ),

]