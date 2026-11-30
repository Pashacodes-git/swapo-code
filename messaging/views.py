from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from learning_sessions.forms import RecordSessionForm
from profiles.views import onboarding_required

from .models import Conversation, Message


def _get_authorized_conversation(request, conversation_id):
    conv = get_object_or_404(
        Conversation.objects.select_related(
            "participant_one__profile", "participant_two__profile"
        ),
        id=conversation_id,
    )
    if not conv.is_participant(request.user):
        raise PermissionDenied("You do not have permission to access this conversation.")
    return conv


@onboarding_required
def inbox_view(request):
    """List all conversations for the logged-in student."""
    conversations = Conversation.for_user(request.user)
    conv_items = []
    for conv in conversations:
        other = conv.other_participant(request.user)
        last_msg = conv.messages.order_by("-created_at").first()
        unread = conv.messages.filter(is_read=False).exclude(sender=request.user).count()
        conv_items.append(
            {
                "conversation": conv,
                "other": other,
                "other_profile": getattr(other, "profile", None),
                "last_message": last_msg,
                "unread_count": unread,
            }
        )

    return render(
        request,
        "messaging/inbox.html",
        {
            "conv_items": conv_items,
            "active_nav": "messages",
        },
    )


@onboarding_required
def start_chat_view(request, user_id):
    """Start or open a 1-to-1 conversation with another verified Woxsen student."""
    target_user = get_object_or_404(
        User, id=user_id, is_email_verified=True, is_active=True
    )
    if target_user.id == request.user.id:
        messages.warning(request, "You cannot start a chat with yourself.")
        return redirect("matching:matches")

    conv, _ = Conversation.get_or_create_between(request.user, target_user)
    return redirect("messaging:conversation_detail", conversation_id=conv.id)


@onboarding_required
def conversation_detail_view(request, conversation_id):
    """Display 1-to-1 conversation history, chat input, and skill-session tracker."""
    conv = _get_authorized_conversation(request, conversation_id)
    other = conv.other_participant(request.user)

    # Mark incoming messages as read
    conv.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    chat_messages = conv.messages.select_related("sender__profile").all()
    sessions = (
        conv.learning_sessions.select_related("teacher__profile", "learner__profile")
        .prefetch_related("confirmations")
        .order_by("-created_at")
    )

    session_items = []
    for sess in sessions:
        confirmed_user_ids = set(sess.confirmations.values_list("user_id", flat=True))
        session_items.append(
            {
                "session": sess,
                "user_confirmed": request.user.id in confirmed_user_ids,
                "partner_confirmed": other.id in confirmed_user_ids,
            }
        )

    all_conversations = Conversation.for_user(request.user)
    sidebar_convs = []
    for c in all_conversations:
        o = c.other_participant(request.user)
        sidebar_convs.append(
            {
                "conversation": c,
                "other_profile": getattr(o, "profile", None),
                "other": o,
                "is_current": c.id == conv.id,
            }
        )

    session_form = RecordSessionForm(
        initial={"session_date": timezone.localdate()},
        partner_name=other.profile.full_name if hasattr(other, "profile") else other.email,
    )

    return render(
        request,
        "messaging/conversation_detail.html",
        {
            "conversation": conv,
            "other": other,
            "other_profile": getattr(other, "profile", None),
            "chat_messages": chat_messages,
            "session_items": session_items,
            "session_form": session_form,
            "sidebar_convs": sidebar_convs,
            "active_nav": "messages",
        },
    )


@onboarding_required
@require_POST
def send_message_view(request, conversation_id):
    """HTTP endpoint for sending a message (works natively and as WebSocket fallback)."""
    conv = _get_authorized_conversation(request, conversation_id)
    content = (request.POST.get("content") or "").strip()

    if not content:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"error": "Message cannot be empty."}, status=400)
        messages.error(request, "Message cannot be empty.")
        return redirect("messaging:conversation_detail", conversation_id=conv.id)

    if len(content) > 2000:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"error": "Message exceeds 2000 characters."}, status=400)
        messages.error(request, "Message cannot exceed 2000 characters.")
        return redirect("messaging:conversation_detail", conversation_id=conv.id)

    msg = Message.objects.create(
        conversation=conv,
        sender=request.user,
        content=content,
    )
    Conversation.objects.filter(id=conv.id).update(updated_at=timezone.now())

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse(
            {
                "id": msg.id,
                "sender_id": msg.sender_id,
                "sender_name": request.user.profile.full_name,
                "content": msg.content,
                "timestamp": timezone.localtime(msg.created_at).strftime("%b %d, %I:%M %p"),
            }
        )

    return redirect("messaging:conversation_detail", conversation_id=conv.id)


@onboarding_required
def poll_messages_view(request, conversation_id):
    """Lightweight JSON polling endpoint when WebSockets are unavailable."""
    conv = _get_authorized_conversation(request, conversation_id)
    after_id = request.GET.get("after_id", "0")
    try:
        after_id_int = int(after_id)
    except ValueError:
        after_id_int = 0

    new_msgs = conv.messages.filter(id__gt=after_id_int).select_related("sender__profile")
    conv.messages.filter(id__gt=after_id_int, is_read=False).exclude(
        sender=request.user
    ).update(is_read=True)

    data = [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "sender_name": m.sender.profile.full_name
            if hasattr(m.sender, "profile")
            else m.sender.email,
            "content": m.content,
            "timestamp": timezone.localtime(m.created_at).strftime("%b %d, %I:%M %p"),
        }
        for m in new_msgs
    ]
    return JsonResponse({"messages": data})
