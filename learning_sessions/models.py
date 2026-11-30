from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from messaging.models import Conversation


class LearningSession(models.Model):
    """A recorded skill-exchange session between two Woxsen students."""

    STATUS_PENDING = "pending"
    STATUS_COMPLETED = "completed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending Confirmation"),
        (STATUS_COMPLETED, "Completed"),
    ]

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="learning_sessions",
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="taught_sessions",
    )
    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="learned_sessions",
    )
    skill_name = models.CharField(max_length=80)
    session_date = models.DateField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_learning_sessions",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-session_date", "-created_at"]

    def clean(self):
        if self.teacher_id == self.learner_id:
            raise ValidationError("Teacher and learner must be two different students.")
        if self.conversation_id:
            participants = {
                self.conversation.participant_one_id,
                self.conversation.participant_two_id,
            }
            if self.teacher_id not in participants or self.learner_id not in participants:
                raise ValidationError(
                    "Both teacher and learner must be participants in the conversation."
                )

    def save(self, *args, **kwargs):
        self.skill_name = " ".join(self.skill_name.strip().split())
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.skill_name}: {self.teacher.email} -> {self.learner.email} ({self.status})"

    def confirm_by(self, user) -> tuple[bool, bool]:
        """
        Record a confirmation from `user`.
        Returns (confirmation_created, session_became_completed).
        """
        if user.id not in (self.teacher_id, self.learner_id):
            raise PermissionError("Only session participants can confirm completion.")

        _, created = SessionConfirmation.objects.get_or_create(
            session=self,
            user=user,
        )
        confirmed_ids = set(self.confirmations.values_list("user_id", flat=True))
        became_completed = False
        if (
            self.teacher_id in confirmed_ids
            and self.learner_id in confirmed_ids
            and self.status != self.STATUS_COMPLETED
        ):
            self.status = self.STATUS_COMPLETED
            self.completed_at = timezone.now()
            self.save(update_fields=["status", "completed_at"])
            became_completed = True
        return created, became_completed


class SessionConfirmation(models.Model):
    """Tracks individual participant confirmation for a LearningSession."""

    session = models.ForeignKey(
        LearningSession,
        on_delete=models.CASCADE,
        related_name="confirmations",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="session_confirmations",
    )
    confirmed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("session", "user")
        ordering = ["confirmed_at"]

    def __str__(self):
        return f"{self.user.email} confirmed session #{self.session_id}"
