from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .models import ChatRoom, ChatNote, ChatEvent, Message, EventMessage, EventParticipant, EventNote
from django.utils import timezone
from datetime import timedelta
from user.models import Profile
from django.http import JsonResponse
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

@login_required
def chat_list(request):
    rooms = ChatRoom.objects.filter(
        Q(user1=request.user) | Q(user2=request.user)
    ).order_by('-created_at')

    for room in rooms:
        room.unread_count = room.messages.filter(
            is_read=False
        ).exclude(
            sender=request.user
        ).count()

    return render(request, 'chat/chat_list.html', {
        'rooms': rooms
    })


@login_required
def chat_page(request, user_id):
    my_profile = Profile.objects.filter(user=request.user).first()

    if my_profile:
        my_profile.last_seen = timezone.now()
        my_profile.save(update_fields=['last_seen'])
    other_user = get_object_or_404(User, id=user_id)
    other_profile = Profile.objects.filter(user=other_user).first()

    is_online = False

    if other_profile:
        is_online = other_profile.last_seen >= timezone.now() - timedelta(minutes=2)
    user1, user2 = sorted(
        [request.user, other_user],
        key=lambda user: user.id
    )

    room, created = ChatRoom.objects.get_or_create(
        user1=user1,
        user2=user2
    )

    room.messages.filter(
        is_read=False
    ).exclude(
        sender=request.user
    ).update(is_read=True)

    messages = room.messages.select_related('sender').order_by('created_at')
    notes = room.notes.order_by('-created_at')
    events = room.events.order_by('date', 'time')

    return render(request, 'chat/chat_page.html', {
        'room': room,
        'other_user': other_user,
        'messages': messages,
        'notes': notes,
        'events': events,
        'other_profile': other_profile,
        'is_online': is_online
    })


@login_required
def add_note(request, room_id):
    room = get_object_or_404(ChatRoom, id=room_id)

    if request.user != room.user1 and request.user != room.user2:
        return redirect('chat_list')

    if request.method == 'POST':
        text = request.POST.get('note_text', '').strip()

        if text:
            ChatNote.objects.create(
                room=room,
                text=text
            )

    if request.user == room.user1:
        other_user = room.user2
    else:
        other_user = room.user1

    return redirect('chat_page', user_id=other_user.id)


@login_required
def delete_note(request, note_id):
    note = get_object_or_404(ChatNote, id=note_id)
    room = note.room

    if request.user != room.user1 and request.user != room.user2:
        return redirect('chat_list')

    if request.method == 'POST':
        note.delete()

    if request.user == room.user1:
        other_user = room.user2
    else:
        other_user = room.user1

    return redirect('chat_page', user_id=other_user.id)
@login_required
def upload_chat_image(request, room_id):
    room = get_object_or_404(ChatRoom, id=room_id)

    if request.user != room.user1 and request.user != room.user2:
        return JsonResponse({'error': 'Нет доступа'}, status=403)

    if request.method == 'POST':
        text = request.POST.get('message', '').strip()
        image = request.FILES.get('image')
        file = request.FILES.get('file')

        if not text and not image and not file:
            return JsonResponse({'error': 'Пустое сообщение'}, status=400)

        message = Message.objects.create(
            room=room,
            sender=request.user,
            text=text,
            image=image,
            file = file
        )

        image_url = ''

        file_url = ''
        file_name = ''

        if message.file:
            file_url = message.file.url
            file_name = message.file.name.split('/')[-1]
        if message.image:
            image_url = message.image.url

        channel_layer = get_channel_layer()

        async_to_sync(channel_layer.group_send)(
            f'chat_{room.id}',
            {
                'type': 'chat_message',
                'message': message.text,
                'sender': request.user.username,
                'created_at': message.created_at.strftime('%d.%m.%Y %H:%M'),
                'image_url': image_url,
                'file_url': file_url,
                'file_name': file_name
            }
        )

        return JsonResponse({'status': 'ok'})

    return JsonResponse({'error': 'Неверный запрос'}, status=400)
@login_required
def event_chat_page(request, event_id):
    event = get_object_or_404(ChatEvent, id=event_id)

    is_creator = event.creator == request.user

    is_participant = EventParticipant.objects.filter(
        event=event,
        user=request.user
    ).exists()

    is_private_chat_user = False

    if event.room:
        is_private_chat_user = (
                event.room.user1 == request.user or
                event.room.user2 == request.user
        )

    if event.is_public:
        if not is_creator and not is_participant:
            return redirect('home')
    else:
        if not is_private_chat_user:
            return redirect('home')

    messages = EventMessage.objects.filter(
        event=event
    ).select_related(
        'sender'
    ).order_by('created_at')

    notes = EventNote.objects.filter(
        event=event
    ).order_by('-created_at')

    return render(request, 'chat/event_chat_page.html', {
        'event': event,
        'messages': messages,
        'notes': notes
    })