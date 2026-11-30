from django import forms
from django.utils import timezone


class RecordSessionForm(forms.Form):
    """Form to record a completed skill-exchange session within a conversation."""

    role = forms.ChoiceField(
        label="Your role in this session",
        choices=[
            ("taught", "I taught this skill"),
            ("learned", "I learned this skill"),
        ],
        widget=forms.Select(attrs={"class": "form-select form-select-sm"}),
    )
    skill_name = forms.CharField(
        label="Skill exchanged",
        max_length=80,
        widget=forms.TextInput(
            attrs={
                "class": "form-control form-control-sm",
                "placeholder": "e.g., Python, Graphic Design",
            }
        ),
    )
    session_date = forms.DateField(
        label="Session date",
        widget=forms.DateInput(
            attrs={
                "type": "date",
                "class": "form-control form-control-sm",
            }
        ),
    )

    def __init__(self, *args, partner_name: str = "partner", **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].choices = [
            ("taught", f"I taught {partner_name}"),
            ("learned", f"I learned from {partner_name}"),
        ]

    def clean_skill_name(self):
        skill = " ".join((self.cleaned_data.get("skill_name") or "").split())
        if len(skill) < 2:
            raise forms.ValidationError("Please enter the skill exchanged.")
        return skill

    def clean_session_date(self):
        dt = self.cleaned_data.get("session_date")
        if dt and dt > timezone.localdate():
            raise forms.ValidationError("Session date cannot be in the future.")
        return dt
