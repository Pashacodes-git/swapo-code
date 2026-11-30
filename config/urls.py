"""
Root URL configuration for SWAPO.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("auth/", include("accounts.urls")),
    path("profile/", include("profiles.urls")),
    path("messages/", include("messaging.urls")),
    path("sessions/", include("learning_sessions.urls")),
    path("", include("matching.urls")),
]
