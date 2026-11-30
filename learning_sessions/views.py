from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from messaging.models import Conversation
from profiles.views import onboarding_required

from .forms import RecordSessionForm
from .models import LearningSession


@onboarding_required
@require_POST
def record_session_view(request, conversation_id):
    """Record a skill-exchange session and add the creator's confirmation."""
    conv = get_object_or_404(Conversation, id=conversation_id)
    if not conv.is_participant(request.user):
        raise PermissionDenied("You are not a participant of this conversation.")

    other = conv.other_participant(request.user)
    partner_name = other.profile.full_name if hasattr(other, "profile") else other.email
    form = RecordSessionForm(request.POST, partner_name=partner_name)

    if not form.is_valid():
        first_err = next(iter(form.errors.values()))[0]
        messages.error(request, f"Could not record session: {first_err}")
        return redirect("messaging:conversation_detail", conversation_id=conv.id)

    role = form.cleaned_data["role"]
    skill_name = form.cleaned_data["skill_name"]
    session_date = form.cleaned_data["session_date"]

    teacher = request.user if role == "taught" else other
    learner = other if role == "taught" else request.user

    with transaction.atomic():
        session = LearningSession.objects.create(
            conversation=conv,
            teacher=teacher,
            learner=learner,
            skill_name=skill_name,
            session_date=session_date,
            created_by=request.user,
        )
        session.confirm_by(request.user)

    messages.success(
        request,
        f"Session for '{skill_name}' recorded! Waiting for {partner_name} to confirm completion.",
    )
    return redirect("messaging:conversation_detail", conversation_id=conv.id)


@onboarding_required
@require_POST
def confirm_session_view(request, session_id):
    """Confirm a pending skill-exchange session."""
    session = get_object_or_404(LearningSession, id=session_id)
    if request.user.id not in (session.teacher_id, session.learner_id):
        raise PermissionDenied("You are not a participant of this session.")

    if session.status == LearningSession.STATUS_COMPLETED:
        messages.info(request, "This session is already completed and counted.")
        return redirect(
            "messaging:conversation_detail", conversation_id=session.conversation_id
        )

    with transaction.atomic():
        created, became_completed = session.confirm_by(request.user)

    if became_completed:
        messages.success(
            request,
            f"Session '{session.skill_name}' confirmed by both students! Your dashboard stats have been updated.",
        )
    elif created:
        messages.success(
            request,
            "Your confirmation has been saved. Waiting for your peer to confirm.",
        )
    else:
        messages.info(request, "You have already confirmed this session.")

    return redirect(
        "messaging:conversation_detail", conversation_id=session.conversation_id
    )
