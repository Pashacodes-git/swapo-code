from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Conversation(models.Model):
    """One-to-one conversation between two verified Woxsen students."""

    participant_one = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations_as_one",
    )
    participant_two = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations_as_two",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["participant_one", "participant_two"],
                name="unique_conversation_pair",
            ),
        ]

    def clean(self):
        if self.participant_one_id == self.participant_two_id:
            raise ValidationError("A student cannot start a conversation with themselves.")

    def save(self, *args, **kwargs):
        # Canonical ordering guarantees uniqueness regardless of who initiated
        if self.participant_one_id and self.participant_two_id:
            if self.participant_one_id > self.participant_two_id:
                self.participant_one_id, self.participant_two_id = (
                    self.participant_two_id,
                    self.participant_one_id,
                )
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Chat: {self.participant_one.email} <-> {self.participant_two.email}"

    def is_participant(self, user) -> bool:
        return user.is_authenticated and user.id in (
            self.participant_one_id,
            self.participant_two_id,
        )

    def other_participant(self, user):
        if user.id == self.participant_one_id:
            return self.participant_two
        return self.participant_one

    @classmethod
    def for_user(cls, user):
        return cls.objects.filter(
            Q(participant_one=user) | Q(participant_two=user)
        ).select_related("participant_one__profile", "participant_two__profile")

    @classmethod
    def get_or_create_between(cls, user_a, user_b):
        if user_a.id == user_b.id:
            raise ValueError("Cannot create a conversation with yourself.")
        p1, p2 = (user_a, user_b) if user_a.id < user_b.id else (user_b, user_a)
        conv, created = cls.objects.get_or_create(
            participant_one=p1,
            participant_two=p2,
        )
        return conv, created


class Message(models.Model):
    """A text message belonging to a one-to-one Conversation."""

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_messages",
    )
    content = models.TextField(max_length=2000)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Message by {self.sender.email} at {self.created_at:%Y-%m-%d %H:%M}"
