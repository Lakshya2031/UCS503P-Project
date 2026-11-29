from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.complaints.models import Category, Complaint, Department, Location
from .models import Role, User


class AccountsTestCase(TestCase):

    def setUp(self):

        self.citizen_role = Role.objects.create(
            name="Citizen",
            description="Citizen",
        )

        self.user = User.objects.create_user(
            username="testcitizen",
            email="citizen@test.com",
            password="TestPassword123",
            role=self.citizen_role,
        )

    def test_login_page_loads(self):

        response = self.client.get(
            reverse("accounts:login")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_register_page_loads(self):

        response = self.client.get(
            reverse("accounts:register")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_login_works(self):

        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "testcitizen",
                "password": "TestPassword123",
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:dashboard"),
        )

    def test_dashboard_requires_login(self):

        response = self.client.get(
            reverse("accounts:dashboard")
        )

        self.assertEqual(
            response.status_code,
            302,
        )

    def test_authenticated_user_can_access_dashboard(self):

        self.client.login(
            username="testcitizen",
            password="TestPassword123",
        )

        response = self.client.get(
            reverse("accounts:dashboard")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        # The dashboard heading renders the role and the word
        # "Dashboard" on separate template lines.
        self.assertContains(
            response,
            "Citizen",
        )

        self.assertContains(
            response,
            "Dashboard",
        )

    def test_user_has_correct_role(self):

        self.assertEqual(
            self.user.role.name,
            "Citizen",
        )

    def test_has_role_method(self):

        self.assertTrue(
            self.user.has_role("Citizen")
        )

        self.assertFalse(
            self.user.has_role("Inspector")
        )


class AnalyticsViewTestCase(TestCase):

    def setUp(self):
        self.admin_role = Role.objects.create(name="Administrator")
        self.citizen_role = Role.objects.create(name="Citizen")
        self.admin = User.objects.create_user(
            username="analytics_admin",
            email="analytics_admin@test.com",
            password="TestPassword123",
            role=self.admin_role,
        )
        self.citizen = User.objects.create_user(
            username="analytics_citizen",
            email="analytics_citizen@test.com",
            password="TestPassword123",
            role=self.citizen_role,
        )
        department = Department.objects.create(name="Public Works")
        category = Category.objects.create(
            name="Road Damage",
            department=department,
        )
        location = Location.objects.create(
            address="Main Road",
            latitude="30.356800",
            longitude="76.364700",
        )
        self.complaint = Complaint.objects.create(
            citizen=self.citizen,
            category=category,
            location=location,
            description="Road repair completed.",
            status=Complaint.Status.CLOSED,
            resolved_at=timezone.now(),
        )

    def test_administrator_can_view_five_month_analytics(self):
        self.client.login(
            username="analytics_admin",
            password="TestPassword123",
        )

        response = self.client.get(reverse("accounts:analytics"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["months"]), 5)
        self.assertEqual(response.context["total_complaints"], 1)
        self.assertEqual(response.context["resolved_complaints"], 1)
        self.assertEqual(response.context["months"][-1]["resolved"], 1)
        self.assertContains(response, "Complaints received and resolved")
        self.assertContains(response, "Complaints by current status")

    def test_non_administrator_cannot_view_analytics(self):
        self.client.login(
            username="analytics_citizen",
            password="TestPassword123",
        )

        response = self.client.get(reverse("accounts:analytics"))

        self.assertEqual(response.status_code, 403)

    def test_administrator_dashboard_links_to_analytics(self):
        self.client.login(
            username="analytics_admin",
            password="TestPassword123",
        )

        response = self.client.get(reverse("accounts:dashboard"))

        self.assertContains(response, reverse("accounts:analytics"))