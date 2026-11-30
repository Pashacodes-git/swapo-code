from django.urls import path

from . import views

app_name = "matching"

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("matches/", views.matches_view, name="matches"),
]
