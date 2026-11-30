from django.contrib import admin

from .models import LearningInterest, StudentProfile, TeachingSkill


class TeachingSkillInline(admin.TabularInline):
    model = TeachingSkill
    extra = 0


class LearningInterestInline(admin.TabularInline):
    model = LearningInterest
    extra = 0


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "degree", "academic_year", "onboarding_completed")
    list_filter = ("degree", "academic_year", "onboarding_completed")
    search_fields = ("full_name", "user__email")
    inlines = [TeachingSkillInline, LearningInterestInline]
