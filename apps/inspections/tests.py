import shutil
import tempfile

from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.accounts.models import Role, User
from apps.complaints.models import (
    Category,
    Complaint,
    ComplaintAssignment,
    Department,
    Location,
)

from .models import Inspection


class InspectorAssignmentTestCase(TestCase):
    """
    Department-wise manual Inspector assignment, from the
    Inspector's side.
    """

    def setUp(self):

        self.supervisor_role = Role.objects.create(
            name="Supervisor"
        )

        self.inspector_role = Role.objects.create(
            name="Inspector"
        )

        self.worker_role = Role.objects.create(
            name="Worker"
        )

        self.citizen_role = Role.objects.create(
            name="Citizen"
        )

        self.public_works = Department.objects.create(
            name="Public Works Department"
        )

        self.electricity = Department.objects.create(
            name="Electricity Department"
        )

        self.road_damage = Category.objects.create(
            name="Road Damage",
            department=self.public_works,
        )

        self.street_light = Category.objects.create(
            name="Street Light",
            department=self.electricity,
        )

        self.citizen = User.objects.create_user(
            username="citizen1",
            email="citizen1@test.com",
            password="TestPassword123",
            role=self.citizen_role,
        )

        self.supervisor1 = User.objects.create_user(
            username="supervisor1",
            email="supervisor1@test.com",
            password="TestPassword123",
            role=self.supervisor_role,
            department=self.public_works,
        )

        self.inspector1 = User.objects.create_user(
            username="inspector1",
            email="inspector1@test.com",
            password="TestPassword123",
            role=self.inspector_role,
            department=self.public_works,
        )

        self.inspector2 = User.objects.create_user(
            username="inspector2",
            email="inspector2@test.com",
            password="TestPassword123",
            role=self.inspector_role,
            department=self.public_works,
        )

        self.inspector3 = User.objects.create_user(
            username="inspector3",
            email="inspector3@test.com",
            password="TestPassword123",
            role=self.inspector_role,
            department=self.electricity,
        )

        self.worker1 = User.objects.create_user(
            username="worker1",
            email="worker1@test.com",
            password="TestPassword123",
            role=self.worker_role,
            department=self.public_works,
        )

        self.worker2 = User.objects.create_user(
            username="worker2",
            email="worker2@test.com",
            password="TestPassword123",
            role=self.worker_role,
            department=self.electricity,
        )

        self.location = Location.objects.create(
            address="Test Street",
            latitude="30.356800",
            longitude="76.364700",
        )

        # Complaint A -> Public Works, assigned to Inspector 1
        self.complaint_a = Complaint.objects.create(
            citizen=self.citizen,
            category=self.road_damage,
            location=self.location,
            description="Damaged road near the market.",
            status=Complaint.Status.ASSIGNED,
        )

        self.assignment_a = ComplaintAssignment.objects.create(
            complaint=self.complaint_a,
            inspector=self.inspector1,
            assigned_by=self.supervisor1,
        )

        media_root = tempfile.mkdtemp()
        media_settings = override_settings(MEDIA_ROOT=media_root)
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)

    def login(self, username):

        self.client.login(
            username=username,
            password="TestPassword123",
        )

    # -----------------------------------------------------
    # TEST 7 / TEST 8 / TEST 9 - list scoping
    # -----------------------------------------------------

    def test_assigned_inspector_sees_complaint(self):

        self.login("inspector1")

        response = self.client.get(
            reverse("inspections:inspector_complaints")
        )

        complaint_ids = [
            complaint.id
            for complaint
            in response.context["pending_complaints"]
        ]

        self.assertIn(
            self.complaint_a.id,
            complaint_ids,
        )

    def test_other_inspector_same_department_does_not_see_complaint(self):

        self.login("inspector2")

        response = self.client.get(
            reverse("inspections:inspector_complaints")
        )

        complaint_ids = [
            complaint.id
            for complaint
            in response.context["pending_complaints"]
        ]

        self.assertNotIn(
            self.complaint_a.id,
            complaint_ids,
        )

    def test_inspector_of_other_department_does_not_see_complaint(self):

        self.login("inspector3")

        response = self.client.get(
            reverse("inspections:inspector_complaints")
        )

        complaint_ids = [
            complaint.id
            for complaint
            in response.context["pending_complaints"]
        ]

        self.assertNotIn(
            self.complaint_a.id,
            complaint_ids,
        )

    def test_unassigned_complaint_is_not_listed(self):
        """
        A complaint that is only SENT_TO_INSPECTOR is still
        waiting for the Supervisor and must not reach any
        Inspector queue.
        """

        waiting = Complaint.objects.create(
            citizen=self.citizen,
            category=self.road_damage,
            location=self.location,
            description="Waiting for assignment.",
            status=Complaint.Status.SENT_TO_INSPECTOR,
        )

        self.login("inspector1")

        response = self.client.get(
            reverse("inspections:inspector_complaints")
        )

        complaint_ids = [
            complaint.id
            for complaint
            in response.context["pending_complaints"]
        ]

        self.assertNotIn(
            waiting.id,
            complaint_ids,
        )

    # -----------------------------------------------------
    # TEST 10 - URL level protection
    # -----------------------------------------------------

    def test_other_inspector_cannot_open_detail_by_url(self):

        self.login("inspector2")

        response = self.client.get(
            reverse(
                "inspections:inspector_complaint_detail",
                args=[self.complaint_a.id],
            )
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_other_department_inspector_cannot_open_detail_by_url(self):

        self.login("inspector3")

        response = self.client.get(
            reverse(
                "inspections:inspector_complaint_detail",
                args=[self.complaint_a.id],
            )
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_other_inspector_cannot_open_inspection_form_by_url(self):

        self.login("inspector2")

        response = self.client.get(
            reverse(
                "inspections:perform_inspection",
                args=[self.complaint_a.id],
            )
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_other_inspector_cannot_post_inspection(self):

        self.login("inspector2")

        response = self.client.post(
            reverse(
                "inspections:perform_inspection",
                args=[self.complaint_a.id],
            ),
            {
                "result": Inspection.Result.CONTINUE,
                "remarks": "Trying to inspect someone "
                           "else's complaint.",
            },
        )

        self.assertEqual(
            response.status_code,
            404,
        )

        self.assertFalse(
            Inspection.objects.filter(
                complaint=self.complaint_a
            ).exists()
        )

        self.complaint_a.refresh_from_db()

        self.assertEqual(
            self.complaint_a.status,
            Complaint.Status.ASSIGNED,
        )

    def test_supervisor_cannot_open_inspector_pages(self):

        self.login("supervisor1")

        response = self.client.get(
            reverse("inspections:inspector_complaints")
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    # -----------------------------------------------------
    # TEST 11 / TEST 12 - inspection by assigned inspector
    # -----------------------------------------------------

    def test_assigned_inspector_can_open_inspection_form(self):

        self.login("inspector1")

        response = self.client.get(
            reverse(
                "inspections:perform_inspection",
                args=[self.complaint_a.id],
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_inspection_continue_sets_inspector_continued(self):

        self.login("inspector1")

        response = self.client.post(
            reverse(
                "inspections:perform_inspection",
                args=[self.complaint_a.id],
            ),
            {
                "result": Inspection.Result.CONTINUE,
                "remarks": "Damage confirmed on site.",
            },
        )

        self.assertRedirects(
            response,
            reverse("inspections:inspector_complaints"),
        )

        inspection = Inspection.objects.get(
            complaint=self.complaint_a
        )

        self.assertEqual(
            inspection.inspector,
            self.inspector1,
        )

        self.complaint_a.refresh_from_db()

        self.assertEqual(
            self.complaint_a.status,
            Complaint.Status.INSPECTOR_CONTINUED,
        )

    def test_inspection_reject_sets_inspector_rejected(self):

        self.login("inspector1")

        self.client.post(
            reverse(
                "inspections:perform_inspection",
                args=[self.complaint_a.id],
            ),
            {
                "result": Inspection.Result.REJECT,
                "remarks": "No damage found on site.",
            },
        )

        self.complaint_a.refresh_from_db()

        self.assertEqual(
            self.complaint_a.status,
            Complaint.Status.INSPECTOR_REJECTED,
        )

    def test_inspected_complaint_cannot_be_inspected_again(self):

        self.login("inspector1")

        self.client.post(
            reverse(
                "inspections:perform_inspection",
                args=[self.complaint_a.id],
            ),
            {
                "result": Inspection.Result.CONTINUE,
                "remarks": "Damage confirmed on site.",
            },
        )

        response = self.client.get(
            reverse(
                "inspections:perform_inspection",
                args=[self.complaint_a.id],
            )
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_inspected_complaint_moves_to_history_list(self):

        self.login("inspector1")

        self.client.post(
            reverse(
                "inspections:perform_inspection",
                args=[self.complaint_a.id],
            ),
            {
                "result": Inspection.Result.CONTINUE,
                "remarks": "Damage confirmed on site.",
            },
        )

        response = self.client.get(
            reverse("inspections:inspector_complaints")
        )

        pending_ids = [
            complaint.id
            for complaint
            in response.context["pending_complaints"]
        ]

        inspected_ids = [
            complaint.id
            for complaint
            in response.context["inspected_complaints"]
        ]

        self.assertNotIn(
            self.complaint_a.id,
            pending_ids,
        )

        self.assertIn(
            self.complaint_a.id,
            inspected_ids,
        )

    # -----------------------------------------------------
    # TEST 13 - reassignment moves visibility
    # -----------------------------------------------------

    def test_reassignment_moves_complaint_between_inspectors(self):

        self.assignment_a.is_active = False
        self.assignment_a.save()

        ComplaintAssignment.objects.create(
            complaint=self.complaint_a,
            inspector=self.inspector2,
            assigned_by=self.supervisor1,
        )

        # Inspector 1 loses access.
        self.login("inspector1")

        response = self.client.get(
            reverse("inspections:inspector_complaints")
        )

        self.assertNotIn(
            self.complaint_a.id,
            [
                complaint.id
                for complaint
                in response.context["pending_complaints"]
            ],
        )

        self.assertEqual(
            self.client.get(
                reverse(
                    "inspections:inspector_complaint_detail",
                    args=[self.complaint_a.id],
                )
            ).status_code,
            404,
        )

        self.client.logout()

        # Inspector 2 gains access.
        self.login("inspector2")

        response = self.client.get(
            reverse("inspections:inspector_complaints")
        )

        self.assertIn(
            self.complaint_a.id,
            [
                complaint.id
                for complaint
                in response.context["pending_complaints"]
            ],
        )

        self.assertEqual(
            self.client.get(
                reverse(
                    "inspections:inspector_complaint_detail",
                    args=[self.complaint_a.id],
                )
            ).status_code,
            200,
        )

        # History is preserved.
        self.assertEqual(
            ComplaintAssignment.objects.filter(
                complaint=self.complaint_a
            ).count(),
            2,
        )

        self.assertEqual(
            ComplaintAssignment.objects.filter(
                complaint=self.complaint_a,
                is_active=False,
            ).get().inspector,
            self.inspector1,
        )

    @override_settings(CENTRAL_SUPERVISOR_USERNAME="supervisor1")
    def test_worker_rework_and_supervisor_close_flow(self):
        inspector_client = self.client
        self.login("inspector1")

        self.client.post(
            reverse(
                "inspections:perform_inspection",
                args=[self.complaint_a.id],
            ),
            {
                "result": Inspection.Result.CONTINUE,
                "remarks": "Complaint confirmed.",
            },
        )
        self.complaint_a.refresh_from_db()
        self.assertEqual(
            self.complaint_a.status,
            Complaint.Status.INSPECTOR_CONTINUED,
        )

        assign_url = reverse(
            "inspections:assign_worker",
            args=[self.complaint_a.id],
        )
        response = self.client.get(assign_url)
        choices = list(response.context["form"].fields["worker"].queryset)
        self.assertIn(self.worker1, choices)
        self.assertNotIn(self.worker2, choices)

        response = self.client.post(assign_url, {"worker": self.worker2.id})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].is_valid())

        self.client.post(assign_url, {"worker": self.worker1.id})
        self.complaint_a.refresh_from_db()
        self.assertEqual(
            self.complaint_a.status,
            Complaint.Status.WORK_ORDER,
        )

        worker_client = self.client_class()
        worker_client.login(
            username="worker1",
            password="TestPassword123",
        )
        response = worker_client.get(reverse("accounts:dashboard"))
        self.assertContains(response, "Assigned Work")

        task_url = reverse(
            "inspections:worker_task_detail",
            args=[self.complaint_a.id],
        )
        self.assertEqual(worker_client.get(task_url).status_code, 200)
        other_worker_client = self.client_class()
        other_worker_client.login(
            username="worker2",
            password="TestPassword123",
        )
        self.assertEqual(other_worker_client.get(task_url).status_code, 404)

        submit_url = reverse(
            "inspections:submit_work",
            args=[self.complaint_a.id],
        )
        response = worker_client.post(
            submit_url,
            {"report": "Repaired the damaged road."},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].is_valid())

        response = worker_client.post(
            submit_url,
            {
                "report": "Repaired the damaged road.",
                "evidence": SimpleUploadedFile(
                    "repair.txt",
                    b"repair evidence",
                    content_type="text/plain",
                ),
            },
        )
        self.assertRedirects(response, task_url)
        self.assertEqual(worker_client.get(task_url).status_code, 200)
        self.complaint_a.refresh_from_db()
        self.assertEqual(
            self.complaint_a.status,
            Complaint.Status.COMPLETED,
        )

        citizen_client = self.client_class()
        citizen_client.login(
            username="citizen1",
            password="TestPassword123",
        )
        response = citizen_client.get(
            reverse("complaints:my_complaints")
        )
        self.assertNotContains(
            response,
            "Inspector-approved completion evidence",
        )

        review_url = reverse(
            "inspections:review_work",
            args=[self.complaint_a.id],
        )
        response = inspector_client.post(
            review_url,
            {"decision": "rework", "inspector_feedback": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].is_valid())

        inspector_client.post(
            review_url,
            {
                "decision": "rework",
                "inspector_feedback": "Add a clear photo of the finished repair.",
            },
        )
        self.complaint_a.refresh_from_db()
        self.assertEqual(self.complaint_a.status, Complaint.Status.REWORK)

        response = worker_client.get(task_url)
        self.assertContains(response, "Add a clear photo")
        worker_client.post(
            submit_url,
            {
                "report": "Repair complete; clear photo attached.",
                "evidence": SimpleUploadedFile(
                    "repair-final.txt",
                    b"updated repair evidence",
                    content_type="text/plain",
                ),
            },
        )
        self.assertEqual(
            self.complaint_a.worker_assignments.first().submissions.count(),
            2,
        )

        inspector_client.post(
            review_url,
            {
                "decision": "approve",
                "inspector_feedback": "Work verified.",
            },
        )
        self.complaint_a.refresh_from_db()
        self.assertEqual(
            self.complaint_a.status,
            Complaint.Status.FINAL_INSPECTION,
        )

        response = citizen_client.get(
            reverse("complaints:my_complaints")
        )
        self.assertContains(
            response,
            "Inspector-approved completion evidence",
        )
        self.assertContains(
            response,
            "View approved worker evidence",
        )
        self.assertContains(
            response,
            "Repair complete; clear photo attached.",
        )

        supervisor_client = self.client_class()
        supervisor_client.login(
            username="supervisor1",
            password="TestPassword123",
        )
        response = supervisor_client.get(
            reverse("complaints:supervisor_pending_assignment")
        )
        self.assertContains(
            response,
            "Worker-Completed Complaints Awaiting Final Review",
        )
        self.assertContains(
            response,
            "View Inspector-approved worker evidence",
        )

        close_url = reverse(
            "complaints:supervisor_close_complaint",
            args=[self.complaint_a.id],
        )
        response = supervisor_client.post(
            close_url,
            {"resolution_message": "   "},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].is_valid())

        response = supervisor_client.post(
            close_url,
            {"resolution_message": "The road repair is complete."},
        )
        self.assertRedirects(
            response,
            reverse(
                "complaints:supervisor_complaint_detail",
                args=[self.complaint_a.id],
            ),
        )
        self.complaint_a.refresh_from_db()
        self.assertEqual(self.complaint_a.status, Complaint.Status.CLOSED)
        self.assertIsNotNone(self.complaint_a.resolved_at)

        response = citizen_client.get(reverse("complaints:my_complaints"))
        self.assertContains(response, "The road repair is complete.")
