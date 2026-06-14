from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.db.models import Q, Case, When, Value, IntegerField
from django.http import JsonResponse
from django.utils import timezone

from user.models import Profile, Hobby, Rating, ProfilePhoto
from chat.models import Message, ChatEvent, EventJoinRequest, EventParticipant

@login_required
def hi(request):
    return render(request, 'main/hi.html')


@login_required
def logout_page(request):

    if request.method == 'POST':
        logout(request)
        return redirect('login')

    return redirect('home')


@login_required
def home(request):
    profile = Profile.objects.filter(user=request.user).first()

    if profile:
        profile.last_seen = timezone.now()
        profile.save(update_fields=['last_seen'])

    profiles = Profile.objects.exclude(user=request.user)

    if profile and profile.city:
        profiles = profiles.annotate(
            same_city=Case(
                When(city__iexact=profile.city, then=Value(1)),
                default=Value(0),
                output_field=IntegerField()
            )
        ).order_by('-same_city')

    unread_messages = Message.objects.filter(
        Q(room__user1=request.user) | Q(room__user2=request.user),
        is_read=False
    ).exclude(
        sender=request.user
    ).count()

    nearest_events = ChatEvent.objects.filter(
        Q(room__user1=request.user) | Q(room__user2=request.user)
    ).order_by('date', 'time')[:5]
    public_events = ChatEvent.objects.filter(
        is_public=True
    ).select_related(
        'creator'
    ).prefetch_related(
        'participants__user'
    ).order_by('date', 'time')[:5]
    event_requests = EventJoinRequest.objects.filter(
        event__creator=request.user,
        status='pending'
    ).select_related(
        'event',
        'user'
    ).order_by('-created_at')
    event_requests_count = event_requests.count()
    my_event_requests = EventJoinRequest.objects.filter(
        user=request.user
    )

    my_event_participations = EventParticipant.objects.filter(
        user=request.user
    )

    requested_event_ids = [
        req.event.id for req in my_event_requests
    ]

    accepted_event_ids = [
        part.event.id for part in my_event_participations
    ]
    hobby = request.GET.get('hobby', '').strip()
    location = request.GET.get('location', '').strip()
    city = request.GET.get('city', '').strip()
    district = request.GET.get('district', '').strip()
    street = request.GET.get('street', '').strip()
    activity_type = request.GET.get('activity_type', '').strip()
    skill_level = request.GET.get('skill_level', '').strip()
    availability = request.GET.get('availability', '').strip()
    gender = request.GET.get('gender', '').strip()
    age_min = request.GET.get('age_min')
    age_max = request.GET.get('age_max')
    looking_for_company = request.GET.get('looking_for_company')
    sort = request.GET.get('sort', '').strip()

    if looking_for_company:
        profiles = profiles.filter(is_looking_for_company=True)

    if hobby:
        profiles = profiles.filter(hobbies__name__icontains=hobby)

    if location:
        profiles = profiles.filter(location__icontains=location)

    if city:
        profiles = profiles.filter(city__icontains=city)

    if district:
        profiles = profiles.filter(district__icontains=district)

    if street:
        profiles = profiles.filter(street__icontains=street)

    if activity_type:
        profiles = profiles.filter(activity_type=activity_type)

    if skill_level:
        profiles = profiles.filter(skill_level=skill_level)

    if availability:
        profiles = profiles.filter(availability=availability)

    if gender:
        profiles = profiles.filter(gender=gender)

    if age_min:
        profiles = profiles.filter(age__gte=age_min)

    if age_max:
        profiles = profiles.filter(age__lte=age_max)

    if sort == 'new':
        profiles = profiles.order_by('-date_registered')
    elif sort == 'rating':
        profiles = sorted(
            profiles,
            key=lambda p: p.get_rating(),
            reverse=True
        )

    return render(request, 'main/home.html', {
        'profile': profile,
        'profiles': profiles,
        'unread_messages': unread_messages,
        'nearest_events': nearest_events,
        'public_events': public_events,
        'event_requests': event_requests,
        'event_requests_count': event_requests_count,
        'requested_event_ids': requested_event_ids,
        'accepted_event_ids': accepted_event_ids
    })


@login_required
def profile_detail(request, user_id):

    my_profile = Profile.objects.filter(user=request.user).first()

    if my_profile:
        my_profile.last_seen = timezone.now()
        my_profile.save(update_fields=['last_seen'])

    profile = get_object_or_404(Profile, user__id=user_id)

    is_my_profile = profile.user == request.user

    if request.method == 'POST' and not is_my_profile:
        value = request.POST.get('value')
        comment = request.POST.get('comment', '').strip()

        if value:
            Rating.objects.update_or_create(
                from_user=request.user,
                to_user=profile.user,
                defaults={
                    'value': value,
                    'comment': comment
                }
            )

        return redirect('profile_detail', user_id=user_id)

    my_rating = Rating.objects.filter(
        from_user=request.user,
        to_user=profile.user
    ).first()

    reviews = Rating.objects.filter(
        to_user=profile.user
    ).select_related('from_user').order_by('-created_at')

    return render(request, 'main/profile_detail.html', {
        'profile': profile,
        'is_my_profile': is_my_profile,
        'my_rating': my_rating,
        'reviews': reviews
    })


@login_required
def delete_profile(request, user_id):
    profile = get_object_or_404(Profile, user__id=user_id)

    if request.user != profile.user:
        return redirect('home')

    if request.method == 'POST':
        user = profile.user
        user.delete()
        return redirect('login')

    return redirect('profile_detail', user_id=user_id)


@login_required
def profile_change(request, user_id):
    profile = get_object_or_404(Profile, user__id=user_id)
    hobbies = Hobby.objects.all()

    if request.user != profile.user:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        description = request.POST.get('description', '').strip()
        location = request.POST.get('location', '').strip()
        city = request.POST.get('city', '').strip()
        district = request.POST.get('district', '').strip()
        street = request.POST.get('street', '').strip()
        image = request.FILES.get('image')
        profile_photos = request.FILES.getlist('profile_photos')

        gender = request.POST.get('gender', '').strip()
        age = request.POST.get('age')
        activity_type = request.POST.get('activity_type', 'both')
        skill_level = request.POST.get('skill_level', 'beginner')
        availability = request.POST.get('availability', '').strip()
        availability_time = request.POST.get('availability_time')
        custom_hobby = request.POST.get('custom_hobby', '').strip()
        selected_hobbies = request.POST.getlist('hobbies')
        is_looking_for_company = request.POST.get('is_looking_for_company') == 'on'

        if username:
            profile.user.username = username

        if password:
            profile.user.set_password(password)

        profile.user.save()

        profile.description = description
        profile.location = location
        profile.city = city
        profile.district = district
        profile.street = street
        profile.gender = gender
        profile.age = age if age else None
        profile.activity_type = activity_type
        profile.skill_level = skill_level
        profile.availability = availability
        profile.availability_time = availability_time if availability_time else None
        profile.custom_hobby = custom_hobby
        profile.is_looking_for_company = is_looking_for_company

        if image:
            profile.image = image

        profile.save()
        profile.hobbies.set(selected_hobbies)

        for photo in profile_photos:
            ProfilePhoto.objects.create(
                profile=profile,
                image=photo
            )

        return redirect('profile_detail', user_id=profile.user.id)

    return render(request, 'main/profile_change.html', {
        'profile': profile,
        'hobbies': hobbies
    })


@login_required
def unread_messages_count(request):
    count = Message.objects.filter(
        Q(room__user1=request.user) | Q(room__user2=request.user),
        is_read=False
    ).exclude(
        sender=request.user
    ).count()

    return JsonResponse({
        'count': count
    })


@login_required
def toggle_company_status(request):
    profile = Profile.objects.filter(user=request.user).first()

    if profile:
        profile.is_looking_for_company = not profile.is_looking_for_company
        profile.save(update_fields=['is_looking_for_company'])

    return redirect('home')


@login_required
def delete_profile_photo(request, photo_id):
    photo = get_object_or_404(ProfilePhoto, id=photo_id)

    if photo.profile.user != request.user:
        return redirect('home')

    if request.method == 'POST':
        user_id = photo.profile.user.id
        photo.delete()
        return redirect('profile_detail', user_id=user_id)

    return redirect('profile_detail', user_id=photo.profile.user.id)
@login_required
def send_event_request(request, event_id):
    event = get_object_or_404(ChatEvent, id=event_id, is_public=True)

    if event.creator == request.user:
        return redirect('home')

    EventJoinRequest.objects.get_or_create(
        event=event,
        user=request.user
    )

    return redirect('home')
@login_required
def accept_event_request(request, request_id):
    join_request = get_object_or_404(EventJoinRequest, id=request_id)

    if join_request.event.creator != request.user:
        return redirect('home')

    if request.method == 'POST':
        join_request.status = 'accepted'
        join_request.save(update_fields=['status'])

        EventParticipant.objects.get_or_create(
            event=join_request.event,
            user=join_request.user
        )

    return redirect('home')


@login_required
def reject_event_request(request, request_id):
    join_request = get_object_or_404(EventJoinRequest, id=request_id)

    if join_request.event.creator != request.user:
        return redirect('home')

    if request.method == 'POST':
        join_request.status = 'rejected'
        join_request.save(update_fields=['status'])

    return redirect('home')
@login_required
def delete_event(request, event_id):
    event = get_object_or_404(
        ChatEvent,
        id=event_id
    )

    if event.creator != request.user:
        return redirect('home')

    if request.method == 'POST':
        event.delete()

    return redirect('home')
@login_required
def leave_event(request, event_id):
    event = get_object_or_404(ChatEvent, id=event_id)

    if event.creator == request.user:
        return redirect('home')

    if request.method == 'POST':
        EventParticipant.objects.filter(
            event=event,
            user=request.user
        ).delete()

    return redirect('home')
@login_required
def remove_participant(request, event_id, user_id):
    event = get_object_or_404(ChatEvent, id=event_id)

    if event.creator != request.user:
        return redirect('home')

    if request.method == 'POST':
        EventParticipant.objects.filter(
            event=event,
            user_id=user_id
        ).delete()

    return redirect('home')
@login_required
def create_public_event(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        date = request.POST.get('date', '').strip()
        time = request.POST.get('time') or None
        description = request.POST.get('description', '').strip()

        if title and date:
            ChatEvent.objects.create(
                room=None,
                creator=request.user,
                title=title,
                date=date,
                time=time,
                description=description,
                is_public=True
            )

    return redirect('home')