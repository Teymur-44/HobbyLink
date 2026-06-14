from django.urls import path
from .views import chat_page, chat_list, add_note, delete_note, upload_chat_image,event_chat_page

urlpatterns = [
    path('', chat_list, name='chat_list'),
    path('<int:user_id>/', chat_page, name='chat_page'),

    path('note/add/<int:room_id>/', add_note, name='add_note'),
    path('note/delete/<int:note_id>/', delete_note, name='delete_note'),
    path('upload-image/<int:room_id>/', upload_chat_image, name='upload_chat_image'),
    path('event-chat/<int:event_id>/', event_chat_page, name='event_chat_page'),
]
