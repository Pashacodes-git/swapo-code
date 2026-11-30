from django.db.models import Count
from django.shortcuts import render

from learning_sessions.models import LearningSession
from profiles.models import LearningInterest, StudentProfile, TeachingSkill
from profiles.views import onboarding_required

from .matching_algorithm import rank_student_matches


@onboarding_required
def dashboard_view(request):
    """Personal student dashboard with real database statistics."""
    profile = request.user.profile

    learning_sessions_attended = LearningSession.objects.filter(
        learner=request.user, status=LearningSession.STATUS_COMPLETED
    ).count()
    teaching_sessions_completed = LearningSession.objects.filter(
        teacher=request.user, status=LearningSession.STATUS_COMPLETED
    ).count()
    skills_offering_count = profile.teaching_skills.count()
    skills_learning_count = profile.learning_interests.count()

    most_shared_skills = list(
        LearningSession.objects.filter(
            teacher=request.user, status=LearningSession.STATUS_COMPLETED
        )
        .values("skill_name")
        .annotate(total=Count("id"))
        .order_by("-total", "skill_name")[:5]
    )

    # Top 3 complementary matches preview
    candidates = (
        StudentProfile.objects.filter(
            onboarding_completed=True,
            user__is_active=True,
            user__is_email_verified=True,
        )
        .exclude(user=request.user)
        .select_related("user")
        .prefetch_related("teaching_skills", "learning_interests")
    )
    top_matches = [
        m for m in rank_student_matches(profile, candidates) if m.score > 0
    ][:3]

    return render(
        request,
        "dashboard/home.html",
        {
            "profile": profile,
            "learning_sessions_attended": learning_sessions_attended,
            "teaching_sessions_completed": teaching_sessions_completed,
            "skills_offering_count": skills_offering_count,
            "skills_learning_count": skills_learning_count,
            "most_shared_skills": most_shared_skills,
            "top_matches": top_matches,
            "active_nav": "home",
        },
    )


@onboarding_required
def matches_view(request):
    """Discover and filter Woxsen students with complementary skill prioritisation."""
    profile = request.user.profile

    query = (request.GET.get("q") or "").strip()
    offer_filter = (request.GET.get("offer") or "").strip()
    learn_filter = (request.GET.get("learn") or "").strip()
    mode = (request.GET.get("mode") or "all").strip()

    candidates = (
        StudentProfile.objects.filter(
            onboarding_completed=True,
            user__is_active=True,
            user__is_email_verified=True,
        )
        .exclude(user=request.user)
        .select_related("user")
        .prefetch_related("teaching_skills", "learning_interests")
    )

    if query:
        candidates = candidates.filter(full_name__icontains=query)
    if offer_filter:
        candidates = candidates.filter(
            teaching_skills__normalized_name__icontains=offer_filter.lower()
        )
    if learn_filter:
        candidates = candidates.filter(
            learning_interests__normalized_name__icontains=learn_filter.lower()
        )

    candidates = candidates.distinct()
    ranked = rank_student_matches(profile, candidates)

    if mode == "mutual":
        ranked = [r for r in ranked if r.they_teach_me and r.i_teach_them]
    elif mode == "can_teach_me":
        ranked = [r for r in ranked if r.they_teach_me]
    elif mode == "wants_my_skill":
        ranked = [r for r in ranked if r.i_teach_them]

    all_offered_skills = sorted(
        set(TeachingSkill.objects.values_list("name", flat=True)),
        key=str.lower,
    )
    all_wanted_skills = sorted(
        set(LearningInterest.objects.values_list("name", flat=True)),
        key=str.lower,
    )

    return render(
        request,
        "matches/matches.html",
        {
            "profile": profile,
            "matches": ranked,
            "query": query,
            "offer_filter": offer_filter,
            "learn_filter": learn_filter,
            "mode": mode,
            "all_offered_skills": all_offered_skills,
            "all_wanted_skills": all_wanted_skills,
            "active_nav": "matches",
        },
    )
