from django.urls import path

from . import views

app_name = "profiles"

urlpatterns = [
    path("onboarding/", views.onboarding_view, name="onboarding"),
    path("", views.my_profile_view, name="my_profile"),
    path("skills/teach/add/", views.add_teaching_skill_view, name="add_teaching_skill"),
    path(
        "skills/teach/<int:skill_id>/remove/",
        views.remove_teaching_skill_view,
        name="remove_teaching_skill",
    ),
    path("skills/learn/add/", views.add_learning_interest_view, name="add_learning_interest"),
    path(
        "skills/learn/<int:skill_id>/remove/",
        views.remove_learning_interest_view,
        name="remove_learning_interest",
    ),
]
