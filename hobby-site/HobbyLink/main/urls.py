from django.urls import path
from .views import hi, home, profile_detail, profile_change, delete_profile, logout_page, unread_messages_count, toggle_company_status, delete_profile_photo, send_event_request, accept_event_request, reject_event_request, delete_event, leave_event, remove_participant, create_public_event

urlpatterns = [
    path('hi/', hi, name='hi'),
    path('home/', home, name='home'),
    path('profile/<int:user_id>/', profile_detail, name='profile_detail'),
    path('profile/<int:user_id>/edit/', profile_change, name='profile_change'),
    path('profile/<int:user_id>/delete/', delete_profile, name='delete_profile'),
    path('logout/', logout_page, name='logout_page'),
    path('unread-messages-count/', unread_messages_count, name='unread_messages_count'),
    path('toggle-company-status/', toggle_company_status, name='toggle_company_status'),
    path('profile/photo/<int:photo_id>/delete/', delete_profile_photo, name='delete_profile_photo'),
    path('event/<int:event_id>/request/', send_event_request, name='send_event_request'),
    path('event-request/<int:request_id>/accept/', accept_event_request, name='accept_event_request'),
    path('event-request/<int:request_id>/reject/', reject_event_request, name='reject_event_request'),
    path('event/<int:event_id>/delete/', delete_event, name='delete_event'),
    path('event/<int:event_id>/leave/', leave_event, name='leave_event'),
    path('event/<int:event_id>/remove/<int:user_id>/', remove_participant, name='remove_participant'),
    path('event/create-public/', create_public_event, name='create_public_event'),
]
