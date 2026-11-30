from django.urls import path

from . import views

app_name = "learning_sessions"

urlpatterns = [
    path(
        "conversation/<int:conversation_id>/record/",
        views.record_session_view,
        name="record",
    ),
    path("<int:session_id>/confirm/", views.confirm_session_view, name="confirm"),
]
