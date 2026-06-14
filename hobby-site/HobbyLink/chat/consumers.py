import json
from datetime import datetime

from channels.generic.websocket import WebsocketConsumer
from asgiref.sync import async_to_sync
from django.utils import timezone

from .models import ChatRoom, Message, ChatNote, ChatEvent, EventParticipant, EventMessage,EventNote

class ChatConsumer(WebsocketConsumer):
    def connect(self):
        self.user = self.scope['user']
        self.room_id = self.scope['url_route']['kwargs']['room_id']

        if not self.user.is_authenticated:
            self.close()
            return

        try:
            self.room = ChatRoom.objects.get(id=self.room_id)
        except ChatRoom.DoesNotExist:
            self.close()
            return

        if self.user.id != self.room.user1.id and self.user.id != self.room.user2.id:
            self.close()
            return

        self.room_group_name = f'chat_{self.room_id}'

        async_to_sync(self.channel_layer.group_add)(
            self.room_group_name,
            self.channel_name
        )

        self.accept()

    def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            async_to_sync(self.channel_layer.group_discard)(
                self.room_group_name,
                self.channel_name
            )

    def receive(self, text_data):
        data = json.loads(text_data)
        action = data.get('action')

        if action == 'message':
            self.create_message(data)

        elif action == 'note_add':
            self.add_note(data)

        elif action == 'note_delete':
            self.delete_note(data)

        elif action == 'event_add':
            self.add_event(data)

        elif action == 'event_delete':
            self.delete_event(data)

    def create_message(self, data):
        message_text = data.get('message', '').strip()

        if not message_text:
            return

        message = Message.objects.create(
            room=self.room,
            sender=self.user,
            text=message_text
        )

        local_time = timezone.localtime(message.created_at)

        async_to_sync(self.channel_layer.group_send)(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': message.text,
                'sender': self.user.username,
                'created_at': local_time.strftime('%d.%m.%Y %H:%M'),
                'image_url': '',
                'file_url': '',
                'file_name': ''
            }
        )

        if self.user == self.room.user1:
            receiver = self.room.user2
        else:
            receiver = self.room.user1

        unread_count = Message.objects.filter(
            room__in=ChatRoom.objects.filter(user1=receiver) | ChatRoom.objects.filter(user2=receiver),
            is_read=False
        ).exclude(
            sender=receiver
        ).count()

        async_to_sync(self.channel_layer.group_send)(
            f'notifications_{receiver.id}',
            {
                'type': 'notification_message',
                'count': unread_count
            }
        )

    def add_note(self, data):
        note_text = data.get('note', '').strip()

        if not note_text:
            return

        note = ChatNote.objects.create(
            room=self.room,
            text=note_text
        )

        async_to_sync(self.channel_layer.group_send)(
            self.room_group_name,
            {
                'type': 'note_added',
                'note_id': note.id,
                'note_text': note.text
            }
        )

    def delete_note(self, data):
        note_id = data.get('note_id')

        try:
            note = ChatNote.objects.get(id=note_id, room=self.room)
        except ChatNote.DoesNotExist:
            return

        note.delete()

        async_to_sync(self.channel_layer.group_send)(
            self.room_group_name,
            {
                'type': 'note_deleted',
                'note_id': note_id
            }
        )

    def add_event(self, data):
        title = data.get('title', '').strip()
        date = data.get('date', '').strip()
        time = data.get('time', '').strip()
        description = data.get('description', '').strip()
        is_public = data.get('is_public', False)

        if not title or not date:
            return

        try:
            event_date = datetime.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            return

        event_time = None

        if time:
            try:
                event_time = datetime.strptime(time, '%H:%M').time()
            except ValueError:
                event_time = None

        event = ChatEvent.objects.create(
            room=self.room,
            creator=self.user,
            title=title,
            date=event_date,
            time=event_time,
            description=description,
            is_public=is_public
        )

        async_to_sync(self.channel_layer.group_send)(
            self.room_group_name,
            {
                'type': 'event_added',
                'event_id': event.id,
                'title': event.title,
                'date': event.date.strftime('%d.%m.%Y'),
                'time': event.time.strftime('%H:%M') if event.time else '',
                'description': event.description,
                'is_public': event.is_public
            }
        )

    def delete_event(self, data):
        event_id = data.get('event_id')

        try:
            event = ChatEvent.objects.get(id=event_id, room=self.room)
        except ChatEvent.DoesNotExist:
            return

        event.delete()

        async_to_sync(self.channel_layer.group_send)(
            self.room_group_name,
            {
                'type': 'event_deleted',
                'event_id': event_id
            }
        )

    def chat_message(self, event):
        self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': event.get('message', ''),
            'sender': event['sender'],
            'created_at': event['created_at'],
            'image_url': event.get('image_url', ''),
            'file_url': event.get('file_url', ''),
            'file_name': event.get('file_name', '')
        }))

    def note_added(self, event):
        self.send(text_data=json.dumps({
            'type': 'note_added',
            'note_id': event['note_id'],
            'note_text': event['note_text']
        }))

    def note_deleted(self, event):
        self.send(text_data=json.dumps({
            'type': 'note_deleted',
            'note_id': event['note_id']
        }))

    def event_added(self, event):
        self.send(text_data=json.dumps({
            'type': 'event_added',
            'event_id': event['event_id'],
            'title': event['title'],
            'date': event['date'],
            'time': event['time'],
            'description': event['description'],
            'is_public': event.get('is_public', False)
        }))

    def event_deleted(self, event):
        self.send(text_data=json.dumps({
            'type': 'event_deleted',
            'event_id': event['event_id']
        }))


class NotificationConsumer(WebsocketConsumer):
    def connect(self):
        self.user = self.scope['user']

        if not self.user.is_authenticated:
            self.close()
            return

        self.group_name = f'notifications_{self.user.id}'

        async_to_sync(self.channel_layer.group_add)(
            self.group_name,
            self.channel_name
        )

        self.accept()

    def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            async_to_sync(self.channel_layer.group_discard)(
                self.group_name,
                self.channel_name
            )

    def notification_message(self, event):
        self.send(text_data=json.dumps({
            'type': 'notification',
            'count': event['count']
        }))

class EventChatConsumer(WebsocketConsumer):
    def connect(self):
        self.user = self.scope['user']
        self.event_id = self.scope['url_route']['kwargs']['event_id']

        if not self.user.is_authenticated:
            self.close()
            return

        try:
            self.event = ChatEvent.objects.get(id=self.event_id)
        except ChatEvent.DoesNotExist:
            self.close()
            return

        is_creator = self.event.creator == self.user

        is_participant = EventParticipant.objects.filter(
            event=self.event,
            user=self.user
        ).exists()

        is_private_chat_user = False

        if self.event.room:
            is_private_chat_user = (
                    self.event.room.user1 == self.user or
                    self.event.room.user2 == self.user
            )

        if self.event.is_public:
            if not is_creator and not is_participant:
                self.close()
                return
        else:
            if not is_private_chat_user:
                self.close()
                return

        self.event_group_name = f'event_chat_{self.event_id}'

        async_to_sync(self.channel_layer.group_add)(
            self.event_group_name,
            self.channel_name
        )

        self.accept()

    def disconnect(self, close_code):
        if hasattr(self, 'event_group_name'):
            async_to_sync(self.channel_layer.group_discard)(
                self.event_group_name,
                self.channel_name
            )

    def receive(self, text_data):
        data = json.loads(text_data)
        action = data.get('action')

        if action == 'message':
            self.create_event_message(data)

        elif action == 'note_add':
            self.add_event_note(data)

        elif action == 'note_delete':
            self.delete_event_note(data)

    def event_chat_message(self, event):
        self.send(text_data=json.dumps({
            'type': 'event_chat_message',
            'message': event['message'],
            'sender': event['sender'],
            'created_at': event['created_at']
        }))

    def create_event_message(self, data):
        message_text = data.get('message', '').strip()

        if not message_text:
            return

        message = EventMessage.objects.create(
            event=self.event,
            sender=self.user,
            text=message_text
        )

        local_time = timezone.localtime(message.created_at)

        async_to_sync(self.channel_layer.group_send)(
            self.event_group_name,
            {
                'type': 'event_chat_message',
                'message': message.text,
                'sender': self.user.username,
                'created_at': local_time.strftime('%d.%m.%Y %H:%M')
            }
        )

    def add_event_note(self, data):
        note_text = data.get('note', '').strip()

        if not note_text:
            return

        note = EventNote.objects.create(
            event=self.event,
            text=note_text
        )

        async_to_sync(self.channel_layer.group_send)(
            self.event_group_name,
            {
                'type': 'event_note_added',
                'note_id': note.id,
                'note_text': note.text
            }
        )

    def delete_event_note(self, data):
        note_id = data.get('note_id')

        try:
            note = EventNote.objects.get(
                id=note_id,
                event=self.event
            )
        except EventNote.DoesNotExist:
            return

        note.delete()

        async_to_sync(self.channel_layer.group_send)(
            self.event_group_name,
            {
                'type': 'event_note_deleted',
                'note_id': note_id
            }
        )

    def event_note_added(self, event):
        self.send(text_data=json.dumps({
            'type': 'event_note_added',
            'note_id': event['note_id'],
            'note_text': event['note_text']
        }))

    def event_note_deleted(self, event):
        self.send(text_data=json.dumps({
            'type': 'event_note_deleted',
            'note_id': event['note_id']
        }))