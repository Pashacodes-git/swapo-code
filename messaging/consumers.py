import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.utils import timezone

from .models import Conversation, Message


class ChatConsumer(AsyncWebsocketConsumer):
    """Real-time WebSocket consumer for 1-to-1 student conversations."""

    async def connect(self):
        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]
        self.room_group_name = f"chat_{self.conversation_id}"
        user = self.scope.get("user")

        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        is_allowed = await self._check_participant(user.id, self.conversation_id)
        if not is_allowed:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if not text_data:
            return
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return

        content = (data.get("content") or "").strip()
        if not content or len(content) > 2000:
            return

        user = self.scope["user"]
        msg_payload = await self._save_message(user.id, self.conversation_id, content)
        if not msg_payload:
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                **msg_payload,
            },
        )

    async def chat_message(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "id": event["id"],
                    "sender_id": event["sender_id"],
                    "sender_name": event["sender_name"],
                    "content": event["content"],
                    "timestamp": event["timestamp"],
                }
            )
        )

    @database_sync_to_async
    def _check_participant(self, user_id, conversation_id):
        conv = Conversation.objects.filter(id=conversation_id).first()
        if not conv:
            return False
        return user_id in (conv.participant_one_id, conv.participant_two_id)

    @database_sync_to_async
    def _save_message(self, user_id, conversation_id, content):
        conv = Conversation.objects.filter(id=conversation_id).first()
        if not conv or user_id not in (conv.participant_one_id, conv.participant_two_id):
            return None
        msg = Message.objects.create(
            conversation=conv,
            sender_id=user_id,
            content=content,
        )
        Conversation.objects.filter(id=conv.id).update(updated_at=timezone.now())
        sender_name = (
            msg.sender.profile.full_name
            if hasattr(msg.sender, "profile")
            else msg.sender.email
        )
        local_time = timezone.localtime(msg.created_at)
        return {
            "id": msg.id,
            "sender_id": msg.sender_id,
            "sender_name": sender_name,
            "content": msg.content,
            "timestamp": local_time.strftime("%b %d, %I:%M %p"),
        }
