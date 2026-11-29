from django import forms
from django.contrib.auth import get_user_model
from django.core.validators import MaxValueValidator, MinValueValidator

from .models import Category, Complaint, Department, Location


User = get_user_model()


def department_inspectors(department):
    """
    Active Inspectors belonging to the given department.

    Returning an empty queryset when no department is given
    keeps the assignment form safe for accounts that have no
    department configured.
    """

    if not department:
        return User.objects.none()

    return User.objects.filter(
        role__name="Inspector",
        department=department,
        is_active=True,
    ).order_by("username")


class ComplaintForm(forms.ModelForm):
    address = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 2,
                "placeholder": "Enter the location/address of the issue",
            }
        ),
    )

    latitude = forms.DecimalField(
        required=True,
        validators=[
            MinValueValidator(-90),
            MaxValueValidator(90),
        ],
        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "step": "0.000001",
                "min": "-90",
                "max": "90",
                "placeholder": "Example: 30.3568",
            }
        ),
    )

    longitude = forms.DecimalField(
        required=True,
        validators=[
            MinValueValidator(-180),
            MaxValueValidator(180),
        ],
        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "step": "0.000001",
                "min": "-180",
                "max": "180",
                "placeholder": "Example: 76.3647",
            }
        ),
    )

    class Meta:
        model = Complaint

        fields = [
            "category",
            "description",
            "media",
        ]

        widgets = {
            "category": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                    "placeholder": (
                        "Describe the infrastructure problem..."
                    ),
                }
            ),
            "media": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                }
            ),
        }

    def clean_category(self):
        category = self.cleaned_data.get("category")

        if not category:
            raise forms.ValidationError(
                "Please select a category."
            )

        return category

class SupervisorReviewForm(forms.ModelForm):

    department = forms.ModelChoiceField(
        queryset=Department.objects.all().order_by("name"),
        empty_label="Select a Department",
        required=True,
        widget=forms.Select(
            attrs={
                "class": "form-select",
            }
        ),
    )

    decision = forms.ChoiceField(
        choices=[
            (
                "continue",
                "Continue to Inspector",
            ),
            (
                "reject",
                "Reject Complaint",
            ),
        ],
        widget=forms.RadioSelect,
        required=True,
    )

    class Meta:
        model = Complaint
        fields = [
            "department",
            "priority",
        ]
        widgets = {
            "priority": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),
        }


class SupervisorResolutionForm(forms.ModelForm):

    class Meta:
        model = Complaint
        fields = ["resolution_message"]
        widgets = {
            "resolution_message": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": (
                        "Tell the citizen how the complaint was resolved."
                    ),
                }
            ),
        }

    def clean_resolution_message(self):
        message = self.cleaned_data["resolution_message"].strip()
        if not message:
            raise forms.ValidationError(
                "Enter a resolution message for the citizen."
            )
        return message


class InspectorAssignmentForm(forms.Form):
    """
    Let a Supervisor manually choose an Inspector from the
    complaint's routed department.

    The queryset is rebuilt for every request from the
    complaint's department, so an Inspector from another
    department cannot be submitted even by editing the
    posted value.
    """

    inspector = forms.ModelChoiceField(
        queryset=User.objects.none(),
        empty_label="Select an Inspector",
        widget=forms.Select(
            attrs={
                "class": "form-select",
            }
        ),
    )

    def __init__(self, *args, department=None, complaint=None, **kwargs):

        super().__init__(*args, **kwargs)

        selected_department = (
            complaint.department
            if complaint and complaint.department
            else (
                complaint.category.department
                if complaint and complaint.category
                else department
            )
        )

        self.fields["inspector"].queryset = (
            department_inspectors(selected_department)
        )