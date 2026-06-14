from django.contrib import admin
from django.contrib.auth.models import User
from .models import Profile, Rating, Hobby

admin.site.register(Profile)
admin.site.register(Rating)
admin.site.register(Hobby)
