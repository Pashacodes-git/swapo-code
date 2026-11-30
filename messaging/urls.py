from django.urls import path

from . import views

app_name = "messaging"

urlpatterns = [
    path("", views.inbox_view, name="inbox"),
    path("start/<int:user_id>/", views.start_chat_view, name="start_chat"),
    path("<int:conversation_id>/", views.conversation_detail_view, name="conversation_detail"),
    path("<int:conversation_id>/send/", views.send_message_view, name="send_message"),
    path("<int:conversation_id>/poll/", views.poll_messages_view, name="poll_messages"),
]
