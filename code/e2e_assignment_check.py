"""
Live end-to-end verification of department-wise manual
Inspector assignment against the real development database.

Creates clearly-labelled test users / complaints only.
Deletes nothing.
"""

import os

import django


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings
from django.test import Client
from django.test.utils import setup_test_environment

from apps.accounts.models import Role, User
from apps.complaints.models import (
    Category,
    Complaint,
    ComplaintAssignment,
    Location,
)
from apps.inspections.models import Inspection


setup_test_environment()

settings.ALLOWED_HOSTS.append("testserver")

PASSWORD = "TestPassword123"

results = []


def check(label, condition, detail=""):
    results.append((label, bool(condition), detail))
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {label} {detail}")


def get_user(username, role_name, department_name):
    role = Role.objects.get(name=role_name)
    dept = (
        Category.objects.filter(
            department__name=department_name
        )
        .first()
        .department
    )

    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            "email": f"{username.lower()}@example.com",
            "role": role,
            "department": dept,
        },
    )

    user.role = role
    user.department = dept
    user.is_active = True
    user.set_password(PASSWORD)
    user.save()

    return user


PW = "Public Works Department"
EL = "Electricity Department"

print("=== test users ===")
sup1 = get_user("test_supervisor_pw", "Supervisor", PW)
sup2 = get_user("test_supervisor_el", "Supervisor", EL)
insp1 = get_user("test_inspector_pw_1", "Inspector", PW)
insp2 = get_user("test_inspector_pw_2", "Inspector", PW)
insp3 = get_user("test_inspector_el_1", "Inspector", EL)

for u in (sup1, sup2, insp1, insp2, insp3):
    print(f"  {u.username:24} {u.role.name:11} {u.department.name}")

citizen_role = Role.objects.get(name="Citizen")
citizen, _ = User.objects.get_or_create(
    username="test_citizen_e2e",
    defaults={
        "email": "test_citizen_e2e@example.com",
        "role": citizen_role,
    },
)
citizen.role = citizen_role
citizen.set_password(PASSWORD)
citizen.save()

road_damage = Category.objects.get(
    name="Road Damage",
    department__name=PW,
)

street_light = Category.objects.get(
    name="Street Light",
    department__name=EL,
)

location = Location.objects.create(
    address="E2E Test Street",
    latitude="30.356800",
    longitude="76.364700",
)

complaint_a = Complaint.objects.create(
    citizen=citizen,
    category=road_damage,
    location=location,
    description="E2E TEST - Public Works road damage.",
)

complaint_e = Complaint.objects.create(
    citizen=citizen,
    category=street_light,
    location=location,
    description="E2E TEST - Electricity street light.",
)

print(
    f"\n=== test complaints: "
    f"A=#{complaint_a.id} (Public Works), "
    f"E=#{complaint_e.id} (Electricity) ===\n"
)

s1 = Client()
s1.login(username=sup1.username, password=PASSWORD)

i1 = Client()
i1.login(username=insp1.username, password=PASSWORD)

i2 = Client()
i2.login(username=insp2.username, password=PASSWORD)

i3 = Client()
i3.login(username=insp3.username, password=PASSWORD)


# ---------------------------------------------------------
# TEST 1 / 2
# ---------------------------------------------------------

r = s1.get("/complaints/supervisor/complaints/")
visible = [c.id for c in r.context["complaints"]]

check(
    "TEST 1  PW supervisor sees PW complaint A",
    complaint_a.id in visible,
)

check(
    "TEST 2  PW supervisor does NOT see EL complaint E",
    complaint_e.id not in visible,
)


# ---------------------------------------------------------
# Supervisor review -> SENT_TO_INSPECTOR
# ---------------------------------------------------------

r = s1.post(
    f"/complaints/supervisor/complaints/{complaint_a.id}/review/",
    {"priority": "high", "decision": "continue"},
)
complaint_a.refresh_from_db()

check(
    "        supervisor review -> SENT_TO_INSPECTOR",
    complaint_a.status == Complaint.Status.SENT_TO_INSPECTOR,
    f"(status={complaint_a.status})",
)


# ---------------------------------------------------------
# TEST 3 / 4
# ---------------------------------------------------------

r = s1.get(
    f"/complaints/supervisor/complaints/{complaint_a.id}/assign/"
)
choices = list(
    r.context["form"].fields["inspector"].queryset
)

check(
    "TEST 3  dropdown contains PW Inspector 1 and 2",
    insp1 in choices and insp2 in choices,
    f"({[u.username for u in choices]})",
)

check(
    "TEST 4  dropdown excludes EL Inspector 3",
    insp3 not in choices,
)


# ---------------------------------------------------------
# TEST 5 / 6
# ---------------------------------------------------------

s1.post(
    f"/complaints/supervisor/complaints/{complaint_a.id}/assign/",
    {"inspector": insp1.id},
)
complaint_a.refresh_from_db()

assignment = complaint_a.active_assignment

check(
    "TEST 5  complaint A assigned to Inspector 1",
    assignment is not None
    and assignment.inspector_id == insp1.id
    and assignment.assigned_by_id == sup1.id
    and assignment.is_active,
)

check(
    "TEST 6  complaint A status is ASSIGNED",
    complaint_a.status == Complaint.Status.ASSIGNED,
    f"(status={complaint_a.status})",
)


# ---------------------------------------------------------
# TEST 7 / 8 / 9
# ---------------------------------------------------------

r = i1.get("/inspections/complaints/")
check(
    "TEST 7  Inspector 1 sees complaint A",
    complaint_a.id
    in [c.id for c in r.context["pending_complaints"]],
)

r = i2.get("/inspections/complaints/")
check(
    "TEST 8  Inspector 2 does NOT see complaint A",
    complaint_a.id
    not in [c.id for c in r.context["pending_complaints"]],
)

r = i3.get("/inspections/complaints/")
check(
    "TEST 9  Inspector 3 does NOT see complaint A",
    complaint_a.id
    not in [c.id for c in r.context["pending_complaints"]],
)


# ---------------------------------------------------------
# TEST 10 - URL level authorization
# ---------------------------------------------------------

detail_url = f"/inspections/complaints/{complaint_a.id}/"
inspect_url = f"/inspections/complaints/{complaint_a.id}/inspect/"

check(
    "TEST 10 Inspector 2 detail URL -> 404",
    i2.get(detail_url).status_code == 404,
    f"(got {i2.get(detail_url).status_code})",
)

check(
    "TEST 10 Inspector 2 inspect URL -> 404",
    i2.get(inspect_url).status_code == 404,
)

check(
    "TEST 10 Inspector 3 detail URL -> 404",
    i3.get(detail_url).status_code == 404,
)

r = i2.post(
    inspect_url,
    {"result": "continue", "remarks": "Should be blocked."},
)
check(
    "TEST 10 Inspector 2 POST inspect -> 404, no Inspection row",
    r.status_code == 404
    and not Inspection.objects.filter(
        complaint=complaint_a
    ).exists(),
)


# ---------------------------------------------------------
# SUPERVISOR cross-department URL authorization
# ---------------------------------------------------------

for suffix, label in (
    ("", "detail"),
    ("review/", "review"),
    ("assign/", "assign"),
):
    url = (
        f"/complaints/supervisor/complaints/"
        f"{complaint_e.id}/{suffix}"
    )
    check(
        f"SEC     PW supervisor -> EL complaint {label} URL = 404",
        s1.get(url).status_code == 404,
        f"(got {s1.get(url).status_code})",
    )

r = s1.post(
    f"/complaints/supervisor/complaints/{complaint_a.id}/assign/",
    {"inspector": insp3.id},
)
complaint_a.refresh_from_db()
check(
    "SEC     posting EL inspector id rejected by form",
    not r.context["form"].is_valid()
    and complaint_a.active_assignment.inspector_id == insp1.id,
)


# ---------------------------------------------------------
# TEST 11 / 12
# ---------------------------------------------------------

check(
    "TEST 11 Inspector 1 can open inspection form",
    i1.get(inspect_url).status_code == 200,
)

i1.post(
    inspect_url,
    {
        "result": "continue",
        "remarks": "E2E TEST - damage confirmed on site.",
    },
)
complaint_a.refresh_from_db()

inspection = Inspection.objects.filter(
    complaint=complaint_a
).first()

check(
    "TEST 12 inspection recorded against Inspector 1",
    inspection is not None
    and inspection.inspector_id == insp1.id,
)

check(
    "TEST 12 complaint A status is INSPECTOR_CONTINUED",
    complaint_a.status == Complaint.Status.INSPECTOR_CONTINUED,
    f"(status={complaint_a.status})",
)


# ---------------------------------------------------------
# TEST 13 - reassignment on a second complaint
# ---------------------------------------------------------

complaint_b = Complaint.objects.create(
    citizen=citizen,
    category=road_damage,
    location=location,
    description="E2E TEST - reassignment complaint.",
    status=Complaint.Status.SENT_TO_INSPECTOR,
)

base = f"/complaints/supervisor/complaints/{complaint_b.id}/assign/"

s1.post(base, {"inspector": insp1.id})
s1.post(base, {"inspector": insp2.id})

complaint_b.refresh_from_db()
history = ComplaintAssignment.objects.filter(
    complaint=complaint_b
).order_by("assigned_at")

check(
    "TEST 13 two assignment rows kept for complaint B",
    history.count() == 2,
    f"(count={history.count()})",
)

check(
    "TEST 13 old assignment (Inspector 1) is inactive",
    history.filter(
        inspector=insp1, is_active=False
    ).exists(),
)

check(
    "TEST 13 new assignment (Inspector 2) is active",
    history.filter(
        inspector=insp2, is_active=True
    ).exists(),
)

r = i1.get("/inspections/complaints/")
check(
    "TEST 13 Inspector 1 no longer sees complaint B",
    complaint_b.id
    not in [c.id for c in r.context["pending_complaints"]],
)

r = i2.get("/inspections/complaints/")
check(
    "TEST 13 Inspector 2 now sees complaint B",
    complaint_b.id
    in [c.id for c in r.context["pending_complaints"]],
)

check(
    "TEST 13 Inspector 1 detail URL for B -> 404",
    i1.get(
        f"/inspections/complaints/{complaint_b.id}/"
    ).status_code
    == 404,
)

check(
    "TEST 13 Inspector 2 detail URL for B -> 200",
    i2.get(
        f"/inspections/complaints/{complaint_b.id}/"
    ).status_code
    == 200,
)


# ---------------------------------------------------------
# Supervisor assignment queue pages render
# ---------------------------------------------------------

r = s1.get("/complaints/supervisor/assignments/")
check(
    "UI      supervisor assignment queue renders",
    r.status_code == 200,
)

r = s1.get(
    f"/complaints/supervisor/complaints/{complaint_b.id}/"
)
check(
    "UI      supervisor detail shows assigned inspector",
    r.status_code == 200
    and b"test_inspector_pw_2" in r.content,
)


# ---------------------------------------------------------
# SUMMARY
# ---------------------------------------------------------

failed = [r for r in results if not r[1]]

print(
    f"\n=== {len(results) - len(failed)}/{len(results)} "
    f"live checks passed ==="
)

if failed:
    print("FAILED:")
    for label, _, detail in failed:
        print(f"  - {label} {detail}")

print(
    f"\nTest data created: complaints "
    f"#{complaint_a.id}, #{complaint_e.id}, #{complaint_b.id}"
)
