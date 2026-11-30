from django import forms

from .models import DEGREE_CHOICES, SUGGESTED_SKILLS, YEAR_CHOICES, StudentProfile


def parse_skill_list(selected_skills: list[str], custom_text: str) -> list[str]:
    """Combine checked suggested skills and comma-separated custom skills, deduplicated."""
    combined = []
    seen = set()
    for raw in list(selected_skills or []) + (custom_text or "").split(","):
        cleaned = " ".join(raw.strip().split())
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            combined.append(cleaned)
    return combined


class PersonalInfoForm(forms.ModelForm):
    """Step 1 of onboarding and profile personal info editing."""

    class Meta:
        model = StudentProfile
        fields = ["full_name", "degree", "academic_year", "bio"]
        widgets = {
            "full_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g., Aarav Sharma",
                    "required": True,
                }
            ),
            "degree": forms.Select(attrs={"class": "form-select"}),
            "academic_year": forms.Select(attrs={"class": "form-select"}),
            "bio": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Share a brief introduction about your background and what excites you to learn or teach.",
                }
            ),
        }

    def clean_full_name(self):
        name = " ".join((self.cleaned_data.get("full_name") or "").split())
        if len(name) < 2:
            raise forms.ValidationError("Please enter your full name.")
        return name


class SkillSelectionForm(forms.Form):
    """Reusable multi-select + custom skill entry form for onboarding."""

    suggested = forms.MultipleChoiceField(
        required=False,
        choices=[(s, s) for s in SUGGESTED_SKILLS],
        widget=forms.CheckboxSelectMultiple,
    )
    custom_skills = forms.CharField(
        required=False,
        label="Add custom skills (comma-separated)",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "e.g., Figma, SQL, Blender, Debate",
            }
        ),
    )

    def clean(self):
        cleaned = super().clean()
        skills = parse_skill_list(
            cleaned.get("suggested", []), cleaned.get("custom_skills", "")
        )
        if not skills:
            raise forms.ValidationError("Please select or enter at least one skill.")
        cleaned["parsed_skills"] = skills
        return cleaned


class InterestsForm(forms.Form):
    """Step 4 of onboarding: academic and personal interests."""

    interests = forms.CharField(
        required=False,
        label="Academic or Personal Interests",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "e.g., AI & Robotics, Entrepreneurship, Photography, Music",
            }
        ),
        help_text="Separate multiple interests with commas.",
    )


class ProfileEditForm(PersonalInfoForm):
    """Full profile editing form for My Profile page."""

    interests = forms.CharField(
        required=False,
        label="Academic & Personal Interests",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "e.g., AI & Robotics, Design Thinking, Chess",
            }
        ),
    )

    class Meta(PersonalInfoForm.Meta):
        fields = ["full_name", "degree", "academic_year", "bio", "interests"]


class AddSingleSkillForm(forms.Form):
    """Form to add a teaching skill or learning interest from My Profile."""

    skill_name = forms.CharField(
        max_length=80,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter a skill (e.g., Python, UI/UX Design)",
            }
        ),
    )

    def clean_skill_name(self):
        name = " ".join((self.cleaned_data.get("skill_name") or "").split())
        if len(name) < 2:
            raise forms.ValidationError("Skill name must be at least 2 characters.")
        return name
