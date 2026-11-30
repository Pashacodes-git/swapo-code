import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

WOXSEN_DOMAIN_ERROR = (
    "SWAPO is exclusively available to Woxsen University students. "
    "Please use your official Woxsen email address."
)


def validate_woxsen_email(value: str) -> str:
    """Validate that an email address belongs to @woxsen.edu.in."""
    email = (value or "").strip().lower()
    domain = getattr(settings, "ALLOWED_UNIVERSITY_DOMAIN", "@woxsen.edu.in").lower()
    if not email.endswith(domain) or email == domain or "@" not in email:
        raise ValidationError(WOXSEN_DOMAIN_ERROR)
    local_part = email.split("@", 1)[0]
    if not local_part:
        raise ValidationError(WOXSEN_DOMAIN_ERROR)
    return email


class UserManager(BaseUserManager):
    """Custom manager for email-based authentication."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("An official Woxsen email address is required.")
        email = self.normalize_email(email).lower()
        validate_woxsen_email(email)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_email_verified", True)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_email_verified", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Custom user model using Woxsen University email as the unique identifier."""

    email = models.EmailField(
        unique=True,
        validators=[validate_woxsen_email],
        verbose_name="Official Woxsen Email",
    )
    is_email_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.email

    @property
    def has_completed_onboarding(self) -> bool:
        return hasattr(self, "profile") and self.profile.onboarding_completed


class EmailVerificationToken(models.Model):
    """One-time verification code and link token for confirming Woxsen email ownership."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="verification_tokens",
    )
    code = models.CharField(max_length=6)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Verification for {self.user.email} (used={self.is_used})"

    @property
    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at

    @property
    def is_valid(self) -> bool:
        return not self.is_used and not self.is_expired

    @classmethod
    def create_for_user(cls, user, ttl_minutes: int = 30):
        # Invalidate previous unused tokens for this user
        cls.objects.filter(user=user, is_used=False).update(is_used=True)
        code = f"{secrets.randbelow(1000000):06d}"
        return cls.objects.create(
            user=user,
            code=code,
            expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
        )
