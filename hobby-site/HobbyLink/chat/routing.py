from django.urls import path
from .consumers import ChatConsumer, NotificationConsumer, EventChatConsumer

websocket_urlpatterns = [
    path('ws/chat/<int:room_id>/', ChatConsumer.as_asgi()),
    path('ws/notifications/', NotificationConsumer.as_asgi()),
    path('ws/event-chat/<int:event_id>/', EventChatConsumer.as_asgi()),
]