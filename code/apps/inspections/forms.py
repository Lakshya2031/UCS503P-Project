from django import forms
from django.contrib.auth import get_user_model

from .models import Inspection, WorkSubmission


User = get_user_model()


class InspectionForm(forms.ModelForm):

    class Meta:
        model = Inspection
        fields = [
            "result",
            "remarks",
            "evidence",
        ]
        widgets = {
            "result": forms.RadioSelect(),
            "remarks": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                    "placeholder": "Enter your inspection findings...",
                }
            ),
            "evidence": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                }
            ),
        }


class WorkerAssignmentForm(forms.Form):

    worker = forms.ModelChoiceField(
        queryset=User.objects.none(),
        empty_label="Select a Worker",
        widget=forms.Select(
            attrs={
                "class": "form-select",
            }
        ),
    )

    def __init__(self, *args, complaint, **kwargs):
        super().__init__(*args, **kwargs)

        department = (
            complaint.department
            or (
                complaint.category.department
                if complaint.category_id
                else None
            )
        )

        if department:
            self.fields["worker"].queryset = User.objects.filter(
                role__name="Worker",
                department=department,
                is_active=True,
            ).order_by("username")


class WorkSubmissionForm(forms.ModelForm):

    class Meta:
        model = WorkSubmission
        fields = ["report", "evidence"]
        widgets = {
            "report": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                    "placeholder": "Describe the work completed.",
                }
            ),
            "evidence": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                }
            ),
        }


class WorkReviewForm(forms.Form):

    decision = forms.ChoiceField(
        choices=[
            ("approve", "Approve and send to Supervisor"),
            ("rework", "Return to Worker for rework"),
        ],
        widget=forms.RadioSelect,
    )

    inspector_feedback = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Explain what should be corrected, if needed.",
            }
        ),
    )

    def clean(self):
        cleaned_data = super().clean()
        if (
            cleaned_data.get("decision") == "rework"
            and not cleaned_data.get("inspector_feedback", "").strip()
        ):
            self.add_error(
                "inspector_feedback",
                "Provide instructions for the Worker.",
            )
        elif cleaned_data.get("inspector_feedback"):
            cleaned_data["inspector_feedback"] = (
                cleaned_data["inspector_feedback"].strip()
            )
        return cleaned_data
