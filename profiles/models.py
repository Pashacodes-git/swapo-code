from django.conf import settings
from django.db import models

SUGGESTED_SKILLS = [
    "Python",
    "C Programming",
    "Java",
    "Web Development",
    "Graphic Design",
    "UI/UX Design",
    "Video Editing",
    "Photography",
    "Public Speaking",
    "Mathematics",
    "Digital Marketing",
    "Content Writing",
    "Presentation Skills",
    "Data Analysis",
    "Excel",
]

DEGREE_CHOICES = [
    ("B.Tech", "B.Tech"),
    ("BBA", "BBA"),
    ("MBA", "MBA"),
    ("B.Des", "B.Des"),
    ("BCA", "BCA"),
    ("BBA LLB", "BBA LLB"),
    ("Other", "Other"),
]

YEAR_CHOICES = [
    ("First Year", "First Year"),
    ("Second Year", "Second Year"),
    ("Third Year", "Third Year"),
    ("Fourth Year", "Fourth Year"),
    ("Other", "Other"),
]


class StudentProfile(models.Model):
    """Profile for a verified Woxsen University student."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    full_name = models.CharField(max_length=120)
    degree = models.CharField(max_length=30, choices=DEGREE_CHOICES, default="B.Tech")
    academic_year = models.CharField(
        max_length=30, choices=YEAR_CHOICES, default="First Year"
    )
    bio = models.TextField(
        max_length=400,
        blank=True,
        verbose_name="Short Personal Introduction",
    )
    interests = models.CharField(
        max_length=300,
        blank=True,
        help_text="Comma-separated academic or personal interests",
    )
    onboarding_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.full_name} ({self.user.email})"

    def initials(self) -> str:
        parts = [p for p in self.full_name.strip().split() if p]
        if not parts:
            return "SW"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[-1][0]).upper()

    def interests_list(self) -> list[str]:
        return [i.strip() for i in self.interests.split(",") if i.strip()]

    def teaching_skill_names(self) -> list[str]:
        return list(self.teaching_skills.values_list("name", flat=True))

    def learning_skill_names(self) -> list[str]:
        return list(self.learning_interests.values_list("name", flat=True))


class TeachingSkill(models.Model):
    """A skill that a student can teach to peers."""

    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="teaching_skills",
    )
    name = models.CharField(max_length=80)
    normalized_name = models.CharField(max_length=80, db_index=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("profile", "normalized_name")
        ordering = ["name"]

    def save(self, *args, **kwargs):
        self.name = " ".join(self.name.strip().split())
        self.normalized_name = self.name.lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} (taught by {self.profile.full_name})"


class LearningInterest(models.Model):
    """A skill that a student wants to learn from peers."""

    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="learning_interests",
    )
    name = models.CharField(max_length=80)
    normalized_name = models.CharField(max_length=80, db_index=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("profile", "normalized_name")
        ordering = ["name"]

    def save(self, *args, **kwargs):
        self.name = " ".join(self.name.strip().split())
        self.normalized_name = self.name.lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} (wanted by {self.profile.full_name})"
