from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    AddSingleSkillForm,
    InterestsForm,
    PersonalInfoForm,
    ProfileEditForm,
    SkillSelectionForm,
)
from .models import SUGGESTED_SKILLS, LearningInterest, StudentProfile, TeachingSkill


def onboarding_required(view_func):
    """Ensure the authenticated user has completed onboarding."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.has_completed_onboarding:
            return redirect("profiles:onboarding")
        return view_func(request, *args, **kwargs)

    return _wrapped


def _get_or_create_profile(user):
    profile, _ = StudentProfile.objects.get_or_create(
        user=user,
        defaults={"full_name": user.email.split("@")[0].replace(".", " ").title()},
    )
    return profile


def _sync_skills(model_cls, profile, skill_names: list[str]):
    """Replace a profile's skill set with the given list of skill names."""
    model_cls.objects.filter(profile=profile).delete()
    for name in skill_names:
        model_cls.objects.get_or_create(
            profile=profile,
            normalized_name=name.lower(),
            defaults={"name": name},
        )


@login_required
def onboarding_view(request):
    """4-step onboarding flow for new Woxsen students."""
    profile = _get_or_create_profile(request.user)
    if profile.onboarding_completed:
        return redirect("matching:dashboard")

    try:
        step = int(request.GET.get("step", 1))
    except (TypeError, ValueError):
        step = 1
    step = max(1, min(step, 4))

    suggested_lower = {s.lower(): s for s in SUGGESTED_SKILLS}

    if request.method == "POST":
        action = request.POST.get("action", "continue")
        current_step = int(request.POST.get("current_step", step))

        if action == "back" and current_step > 1:
            return redirect(f"{request.path}?step={current_step - 1}")

        if current_step == 1:
            form = PersonalInfoForm(request.POST, instance=profile)
            if form.is_valid():
                form.save()
                return redirect(f"{request.path}?step=2")
            step = 1
        elif current_step == 2:
            form = SkillSelectionForm(request.POST)
            if form.is_valid():
                _sync_skills(TeachingSkill, profile, form.cleaned_data["parsed_skills"])
                return redirect(f"{request.path}?step=3")
            step = 2
        elif current_step == 3:
            form = SkillSelectionForm(request.POST)
            if form.is_valid():
                _sync_skills(LearningInterest, profile, form.cleaned_data["parsed_skills"])
                return redirect(f"{request.path}?step=4")
            step = 3
        elif current_step == 4:
            form = InterestsForm(request.POST)
            if form.is_valid():
                profile.interests = form.cleaned_data["interests"]
                profile.onboarding_completed = True
                profile.save(update_fields=["interests", "onboarding_completed", "updated_at"])
                messages.success(
                    request,
                    f"Welcome to SWAPO, {profile.full_name}! Your profile is ready.",
                )
                return redirect("matching:dashboard")
            step = 4
    else:
        if step == 1:
            form = PersonalInfoForm(instance=profile)
        elif step == 2:
            existing = list(profile.teaching_skills.values_list("name", flat=True))
            selected = [suggested_lower[s.lower()] for s in existing if s.lower() in suggested_lower]
            custom = ", ".join(s for s in existing if s.lower() not in suggested_lower)
            form = SkillSelectionForm(initial={"suggested": selected, "custom_skills": custom})
        elif step == 3:
            existing = list(profile.learning_interests.values_list("name", flat=True))
            selected = [suggested_lower[s.lower()] for s in existing if s.lower() in suggested_lower]
            custom = ", ".join(s for s in existing if s.lower() not in suggested_lower)
            form = SkillSelectionForm(initial={"suggested": selected, "custom_skills": custom})
        else:
            form = InterestsForm(initial={"interests": profile.interests})

    step_labels = [
        (1, "Personal Info"),
        (2, "Skills to Teach"),
        (3, "Skills to Learn"),
        (4, "Interests & Finish"),
    ]
    progress_percent = int((step / 4) * 100)

    return render(
        request,
        "profiles/onboarding.html",
        {
            "profile": profile,
            "form": form,
            "step": step,
            "step_labels": step_labels,
            "progress_percent": progress_percent,
            "suggested_skills": SUGGESTED_SKILLS,
        },
    )


@onboarding_required
def my_profile_view(request):
    """View and edit the logged-in student's profile, teaching skills, and learning interests."""
    profile = request.user.profile
    form = ProfileEditForm(request.POST or None, instance=profile)
    teach_form = AddSingleSkillForm(prefix="teach")
    learn_form = AddSingleSkillForm(prefix="learn")

    if request.method == "POST" and "save_profile" in request.POST:
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("profiles:my_profile")

    existing_teach = set(profile.teaching_skills.values_list("normalized_name", flat=True))
    existing_learn = set(profile.learning_interests.values_list("normalized_name", flat=True))

    return render(
        request,
        "profiles/my_profile.html",
        {
            "profile": profile,
            "form": form,
            "teach_form": teach_form,
            "learn_form": learn_form,
            "teaching_skills": profile.teaching_skills.all(),
            "learning_interests": profile.learning_interests.all(),
            "available_teach_suggestions": [
                s for s in SUGGESTED_SKILLS if s.lower() not in existing_teach
            ],
            "available_learn_suggestions": [
                s for s in SUGGESTED_SKILLS if s.lower() not in existing_learn
            ],
            "active_nav": "profile",
        },
    )


@onboarding_required
@require_POST
def add_teaching_skill_view(request):
    profile = request.user.profile
    form = AddSingleSkillForm(request.POST, prefix="teach")
    quick_skill = request.POST.get("quick_skill", "").strip()

    skill_name = None
    if quick_skill:
        skill_name = " ".join(quick_skill.split())
    elif form.is_valid():
        skill_name = form.cleaned_data["skill_name"]

    if skill_name:
        _, created = TeachingSkill.objects.get_or_create(
            profile=profile,
            normalized_name=skill_name.lower(),
            defaults={"name": skill_name},
        )
        if created:
            messages.success(request, f"Added '{skill_name}' to your teaching skills.")
        else:
            messages.info(request, f"'{skill_name}' is already in your teaching skills.")
    else:
        messages.error(request, "Please enter a valid skill name.")

    return redirect("profiles:my_profile")


@onboarding_required
@require_POST
def remove_teaching_skill_view(request, skill_id):
    skill = get_object_or_404(TeachingSkill, id=skill_id, profile=request.user.profile)
    name = skill.name
    skill.delete()
    messages.success(request, f"Removed '{name}' from your teaching skills.")
    return redirect("profiles:my_profile")


@onboarding_required
@require_POST
def add_learning_interest_view(request):
    profile = request.user.profile
    form = AddSingleSkillForm(request.POST, prefix="learn")
    quick_skill = request.POST.get("quick_skill", "").strip()

    skill_name = None
    if quick_skill:
        skill_name = " ".join(quick_skill.split())
    elif form.is_valid():
        skill_name = form.cleaned_data["skill_name"]

    if skill_name:
        _, created = LearningInterest.objects.get_or_create(
            profile=profile,
            normalized_name=skill_name.lower(),
            defaults={"name": skill_name},
        )
        if created:
            messages.success(request, f"Added '{skill_name}' to your learning interests.")
        else:
            messages.info(request, f"'{skill_name}' is already in your learning interests.")
    else:
        messages.error(request, "Please enter a valid skill name.")

    return redirect("profiles:my_profile")


@onboarding_required
@require_POST
def remove_learning_interest_view(request, skill_id):
    skill = get_object_or_404(LearningInterest, id=skill_id, profile=request.user.profile)
    name = skill.name
    skill.delete()
    messages.success(request, f"Removed '{name}' from your learning interests.")
    return redirect("profiles:my_profile")
