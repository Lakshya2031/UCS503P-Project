from django.test import TestCase, override_settings
from django.urls import reverse
from unittest.mock import MagicMock, patch

from apps.accounts.models import Role, User

from .models import (
    Category,
    Complaint,
    ComplaintAssignment,
    Department,
    Location,
)


class LocationFeatureTestCase(TestCase):

    def setUp(self):
        citizen_role = Role.objects.create(name="Citizen")
        self.citizen = User.objects.create_user(
            username="location_citizen",
            password="TestPassword123",
            role=citizen_role,
        )
        self.client.login(
            username="location_citizen",
            password="TestPassword123",
        )

    def test_report_form_contains_location_action(self):
        response = self.client.get(reverse("complaints:report_issue"))

        self.assertContains(response, 'id="use-my-location"')
        self.assertContains(
            response,
            'data-reverse-geocode-url="/complaints/reverse-geocode/"',
        )

    def test_reverse_geocode_rejects_invalid_coordinates(self):
        response = self.client.get(
            reverse("complaints:reverse_geocode"),
            {"lat": "91", "lon": "20"},
        )

        self.assertEqual(response.status_code, 400)

    @patch("apps.complaints.views.urlopen")
    def test_reverse_geocode_returns_readable_address(self, mock_urlopen):
        api_response = MagicMock()
        api_response.read.return_value = (
            b'{"display_name": "Main Road, Jaipur, Rajasthan, India"}'
        )
        api_response.__enter__.return_value = api_response
        mock_urlopen.return_value = api_response

        response = self.client.get(
            reverse("complaints:reverse_geocode"),
            {"lat": "26.9124", "lon": "75.7873"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["address"],
            "Main Road, Jaipur, Rajasthan, India",
        )


class SupervisorAssignmentTestCase(TestCase):
    """
    Department-wise manual Inspector assignment, from the
    Supervisor's side.
    """

    def setUp(self):

        self.supervisor_role = Role.objects.create(
            name="Supervisor"
        )

        self.inspector_role = Role.objects.create(
            name="Inspector"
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

        # Supervisor 1 -> Public Works
        self.supervisor1 = User.objects.create_user(
            username="supervisor1",
            email="supervisor1@test.com",
            password="TestPassword123",
            role=self.supervisor_role,
            department=self.public_works,
        )

        # Supervisor 2 -> Electricity
        self.supervisor2 = User.objects.create_user(
            username="supervisor2",
            email="supervisor2@test.com",
            password="TestPassword123",
            role=self.supervisor_role,
            department=self.electricity,
        )

        # Inspector 1, Inspector 2 -> Public Works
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

        # Inspector 3 -> Electricity
        self.inspector3 = User.objects.create_user(
            username="inspector3",
            email="inspector3@test.com",
            password="TestPassword123",
            role=self.inspector_role,
            department=self.electricity,
        )

        self.location = Location.objects.create(
            address="Test Street",
            latitude="30.356800",
            longitude="76.364700",
        )

        # Complaint A -> Public Works
        self.complaint_a = Complaint.objects.create(
            citizen=self.citizen,
            category=self.road_damage,
            location=self.location,
            description="Damaged road near the market.",
            status=Complaint.Status.SENT_TO_INSPECTOR,
        )

        # Complaint B -> Electricity
        self.complaint_b = Complaint.objects.create(
            citizen=self.citizen,
            category=self.street_light,
            location=self.location,
            description="Street light not working.",
            status=Complaint.Status.SENT_TO_INSPECTOR,
        )

    def login_supervisor1(self):

        self.client.login(
            username="supervisor1",
            password="TestPassword123",
        )

    @override_settings(CENTRAL_SUPERVISOR_USERNAME="supervisor1")
    def test_selected_department_is_used_for_inspector_routing(self):
        self.login_supervisor1()

        self.client.post(
            reverse(
                "complaints:supervisor_complaint_review",
                args=[self.complaint_a.id],
            ),
            {
                "department": self.electricity.id,
                "priority": Complaint.Priority.HIGH,
                "decision": "continue",
            },
        )

        self.complaint_a.refresh_from_db()
        self.assertEqual(self.complaint_a.department, self.electricity)

        response = self.client.get(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_a.id],
            )
        )
        inspector_choices = list(
            response.context["form"].fields["inspector"].queryset
        )
        self.assertIn(self.inspector3, inspector_choices)
        self.assertNotIn(self.inspector1, inspector_choices)

        worker_role = Role.objects.create(name="Worker")
        electricity_worker = User.objects.create_user(
            username="electricity_worker",
            email="electricity_worker@test.com",
            password="TestPassword123",
            role=worker_role,
            department=self.electricity,
        )
        public_works_worker = User.objects.create_user(
            username="public_works_worker",
            email="public_works_worker@test.com",
            password="TestPassword123",
            role=worker_role,
            department=self.public_works,
        )
        self.client.post(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_a.id],
            ),
            {"inspector": self.inspector3.id},
        )

        inspector_client = self.client_class()
        inspector_client.login(
            username="inspector3",
            password="TestPassword123",
        )
        inspector_client.post(
            reverse(
                "inspections:perform_inspection",
                args=[self.complaint_a.id],
            ),
            {
                "result": "continue",
                "remarks": "Complaint confirmed.",
            },
        )
        worker_response = inspector_client.get(
            reverse(
                "inspections:assign_worker",
                args=[self.complaint_a.id],
            )
        )
        worker_choices = list(
            worker_response.context["form"].fields["worker"].queryset
        )
        self.assertIn(electricity_worker, worker_choices)
        self.assertNotIn(public_works_worker, worker_choices)

    # -----------------------------------------------------
    # TEST 1 / TEST 2 - department scoped complaint lists
    # -----------------------------------------------------

    def test_supervisor_sees_only_own_department_complaints(self):

        submitted_public_works = Complaint.objects.create(
            citizen=self.citizen,
            category=self.road_damage,
            location=self.location,
            description="Pothole on main road.",
            status=Complaint.Status.SUBMITTED,
        )

        submitted_electricity = Complaint.objects.create(
            citizen=self.citizen,
            category=self.street_light,
            location=self.location,
            description="Broken pole.",
            status=Complaint.Status.SUBMITTED,
        )

        self.login_supervisor1()

        response = self.client.get(
            reverse("complaints:supervisor_complaints")
        )

        complaint_ids = [
            complaint.id
            for complaint in response.context["complaints"]
        ]

        self.assertIn(
            submitted_public_works.id,
            complaint_ids,
        )

        self.assertNotIn(
            submitted_electricity.id,
            complaint_ids,
        )

    def test_assignment_queue_is_department_scoped(self):

        self.login_supervisor1()

        response = self.client.get(
            reverse(
                "complaints:supervisor_pending_assignment"
            )
        )

        pending_ids = [
            complaint.id
            for complaint
            in response.context["pending_complaints"]
        ]

        self.assertIn(
            self.complaint_a.id,
            pending_ids,
        )

        self.assertNotIn(
            self.complaint_b.id,
            pending_ids,
        )

    # -----------------------------------------------------
    # TEST 3 / TEST 4 - inspector dropdown scoping
    # -----------------------------------------------------

    def test_inspector_choices_limited_to_own_department(self):

        self.login_supervisor1()

        response = self.client.get(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_a.id],
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        choices = list(
            response.context["form"]
            .fields["inspector"]
            .queryset
        )

        self.assertIn(self.inspector1, choices)
        self.assertIn(self.inspector2, choices)
        self.assertNotIn(self.inspector3, choices)

    def test_inactive_inspector_is_not_selectable(self):

        self.inspector2.is_active = False
        self.inspector2.save()

        self.login_supervisor1()

        response = self.client.get(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_a.id],
            )
        )

        choices = list(
            response.context["form"]
            .fields["inspector"]
            .queryset
        )

        self.assertIn(self.inspector1, choices)
        self.assertNotIn(self.inspector2, choices)

    def test_new_inspector_is_selectable_without_code_change(self):
        """
        Adding an Inspector is a data operation only.
        """

        inspector4 = User.objects.create_user(
            username="inspector4",
            email="inspector4@test.com",
            password="TestPassword123",
            role=self.inspector_role,
            department=self.public_works,
        )

        self.login_supervisor1()

        response = self.client.get(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_a.id],
            )
        )

        self.assertIn(
            inspector4,
            list(
                response.context["form"]
                .fields["inspector"]
                .queryset
            ),
        )

    # -----------------------------------------------------
    # TEST 5 / TEST 6 - manual assignment
    # -----------------------------------------------------

    def test_supervisor_can_assign_complaint_to_inspector(self):

        self.login_supervisor1()

        response = self.client.post(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_a.id],
            ),
            {
                "inspector": self.inspector1.id,
            },
        )

        self.assertRedirects(
            response,
            reverse(
                "complaints:supervisor_complaint_detail",
                args=[self.complaint_a.id],
            ),
        )

        assignment = ComplaintAssignment.objects.get(
            complaint=self.complaint_a
        )

        self.assertEqual(
            assignment.inspector,
            self.inspector1,
        )

        self.assertEqual(
            assignment.assigned_by,
            self.supervisor1,
        )

        self.assertTrue(assignment.is_active)

        self.complaint_a.refresh_from_db()

        self.assertEqual(
            self.complaint_a.status,
            Complaint.Status.ASSIGNED,
        )

    # -----------------------------------------------------
    # SECURITY - cross department protection
    # -----------------------------------------------------

    def test_supervisor_cannot_open_other_department_detail(self):

        self.login_supervisor1()

        response = self.client.get(
            reverse(
                "complaints:supervisor_complaint_detail",
                args=[self.complaint_b.id],
            )
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_supervisor_cannot_review_other_department_complaint(self):

        self.login_supervisor1()

        response = self.client.get(
            reverse(
                "complaints:supervisor_complaint_review",
                args=[self.complaint_b.id],
            )
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_supervisor_cannot_assign_other_department_complaint(self):

        self.login_supervisor1()

        response = self.client.get(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_b.id],
            )
        )

        self.assertEqual(
            response.status_code,
            404,
        )

        self.assertFalse(
            ComplaintAssignment.objects.filter(
                complaint=self.complaint_b
            ).exists()
        )

    def test_supervisor_cannot_post_inspector_of_other_department(self):
        """
        Editing the posted inspector id must be rejected by the
        form queryset, not only hidden in the dropdown.
        """

        self.login_supervisor1()

        response = self.client.post(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_a.id],
            ),
            {
                "inspector": self.inspector3.id,
            },
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertFalse(
            response.context["form"].is_valid()
        )

        self.assertFalse(
            ComplaintAssignment.objects.filter(
                complaint=self.complaint_a
            ).exists()
        )

        self.complaint_a.refresh_from_db()

        self.assertEqual(
            self.complaint_a.status,
            Complaint.Status.SENT_TO_INSPECTOR,
        )

    def test_inspector_cannot_open_supervisor_assignment_page(self):

        self.client.login(
            username="inspector1",
            password="TestPassword123",
        )

        response = self.client.get(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_a.id],
            )
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_supervisor_without_department_sees_nothing(self):

        supervisor_no_dept = User.objects.create_user(
            username="supervisor_no_dept",
            email="supervisor_no_dept@test.com",
            password="TestPassword123",
            role=self.supervisor_role,
        )

        self.client.login(
            username="supervisor_no_dept",
            password="TestPassword123",
        )

        response = self.client.get(
            reverse(
                "complaints:supervisor_complaint_detail",
                args=[self.complaint_a.id],
            )
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_assignment_blocked_for_unreviewed_complaint(self):

        unreviewed = Complaint.objects.create(
            citizen=self.citizen,
            category=self.road_damage,
            location=self.location,
            description="Not reviewed yet.",
            status=Complaint.Status.SUBMITTED,
        )

        self.login_supervisor1()

        response = self.client.post(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[unreviewed.id],
            ),
            {
                "inspector": self.inspector1.id,
            },
        )

        self.assertRedirects(
            response,
            reverse(
                "complaints:supervisor_complaint_detail",
                args=[unreviewed.id],
            ),
        )

        self.assertFalse(
            ComplaintAssignment.objects.filter(
                complaint=unreviewed
            ).exists()
        )

    # -----------------------------------------------------
    # TEST 13 - reassignment preserves history
    # -----------------------------------------------------

    def test_reassignment_preserves_history(self):

        self.login_supervisor1()

        self.client.post(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_a.id],
            ),
            {
                "inspector": self.inspector1.id,
            },
        )

        self.client.post(
            reverse(
                "complaints:supervisor_assign_inspector",
                args=[self.complaint_a.id],
            ),
            {
                "inspector": self.inspector2.id,
            },
        )

        assignments = ComplaintAssignment.objects.filter(
            complaint=self.complaint_a
        )

        self.assertEqual(
            assignments.count(),
            2,
        )

        old_assignment = assignments.get(
            inspector=self.inspector1
        )

        new_assignment = assignments.get(
            inspector=self.inspector2
        )

        self.assertFalse(old_assignment.is_active)

        self.assertTrue(new_assignment.is_active)

        self.complaint_a.refresh_from_db()

        self.assertEqual(
            self.complaint_a.status,
            Complaint.Status.ASSIGNED,
        )

        self.assertEqual(
            self.complaint_a.active_assignment,
            new_assignment,
        )

    def test_reassigning_same_inspector_creates_no_duplicate(self):

        self.login_supervisor1()

        for _ in range(2):

            self.client.post(
                reverse(
                    "complaints:supervisor_assign_inspector",
                    args=[self.complaint_a.id],
                ),
                {
                    "inspector": self.inspector1.id,
                },
            )

        self.assertEqual(
            ComplaintAssignment.objects.filter(
                complaint=self.complaint_a
            ).count(),
            1,
        )
