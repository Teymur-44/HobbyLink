from django.db import models
from django.contrib.auth.models import User


class ChatRoom(models.Model):
    user1 = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chatrooms_as_user1')
    user2 = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chatrooms_as_user2')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user1', 'user2'], name='unique_chat_room')
        ]

    def __str__(self):
        return f'{self.user1.username} - {self.user2.username}'


class Message(models.Model):
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_chat_messages')
    text = models.TextField()
    image = models.ImageField(
        upload_to='chat_images/',
        blank=True,
        null=True
    )
    file = models.FileField(
        upload_to='chat_files/',
        blank=True,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.sender.username}: {self.text[:30]}'


class ChatNote(models.Model):
    room = models.ForeignKey(
        ChatRoom,
        on_delete=models.CASCADE,
        related_name='notes'
    )

    text = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.text[:30]


class ChatEvent(models.Model):
    room = models.ForeignKey(
        ChatRoom,
        on_delete=models.CASCADE,
        related_name='events',
        null=True,
        blank=True
    )

    creator = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_events',
        null=True,
        blank=True
    )

    title = models.CharField(max_length=200)

    date = models.DateField()

    time = models.TimeField(
        null=True,
        blank=True
    )

    description = models.TextField(
        blank=True
    )

    is_public = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.title


class EventJoinRequest(models.Model):
    event = models.ForeignKey(
        ChatEvent,
        on_delete=models.CASCADE,
        related_name='join_requests'
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='event_join_requests'
    )

    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Ожидает'),
            ('accepted', 'Принята'),
            ('rejected', 'Отклонена')
        ],
        default='pending'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['event', 'user'],
                name='unique_event_join_request'
            )
        ]

    def __str__(self):
        return f'{self.user.username} -> {self.event.title}: {self.status}'


class EventParticipant(models.Model):
    event = models.ForeignKey(
        ChatEvent,
        on_delete=models.CASCADE,
        related_name='participants'
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='event_participations'
    )

    joined_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['event', 'user'],
                name='unique_event_participant'
            )
        ]

    def __str__(self):
        return f'{self.user.username} участвует в {self.event.title}'

class EventMessage(models.Model):
    event = models.ForeignKey(
        ChatEvent,
        on_delete=models.CASCADE,
        related_name='event_messages'
    )

    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sent_event_messages'
    )

    text = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f'{self.sender.username}: {self.text[:30]}'
class EventNote(models.Model):
    event = models.ForeignKey(
        ChatEvent,
        on_delete=models.CASCADE,
        related_name='event_notes'
    )

    text = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.text[:30]