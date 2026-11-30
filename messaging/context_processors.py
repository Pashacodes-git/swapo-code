from .models import Message


def unread_messages_count(request):
    """Provide unread message count for sidebar badge on authenticated pages."""
    if request.user.is_authenticated and getattr(request.user, "is_email_verified", False):
        count = (
            Message.objects.filter(
                conversation__participant_one=request.user, is_read=False
            )
            .exclude(sender=request.user)
            .count()
            + Message.objects.filter(
                conversation__participant_two=request.user, is_read=False
            )
            .exclude(sender=request.user)
            .count()
        )
        return {"unread_messages_count": count}
    return {"unread_messages_count": 0}
