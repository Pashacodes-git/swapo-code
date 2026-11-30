from django.contrib import admin

from .models import LearningSession, SessionConfirmation


class SessionConfirmationInline(admin.TabularInline):
    model = SessionConfirmation
    extra = 0


@admin.register(LearningSession)
class LearningSessionAdmin(admin.ModelAdmin):
    list_display = ("skill_name", "teacher", "learner", "session_date", "status")
    list_filter = ("status", "session_date")
    search_fields = ("skill_name", "teacher__email", "learner__email")
    inlines = [SessionConfirmationInline]
