from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.db.models import Avg
from django.contrib.auth.models import User


class Hobby(models.Model):
    name = models.CharField(max_length=250, unique=True)

    def __str__(self):
        return self.name


class Rating(models.Model):
    from_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_ratings')
    to_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_ratings')
    value = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['from_user', 'to_user'], name='unique_user_rating')
        ]

    def __str__(self):
        return f'{self.from_user.username} -> {self.to_user.username}: {self.value}'

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    description = models.TextField(blank=True)
    location = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    street = models.CharField(max_length=100, blank=True)
    image = models.ImageField(upload_to='users_avatar/', default='default.svg', blank=True)
    date_registered = models.DateTimeField(auto_now_add=True)
    custom_hobby = models.CharField(max_length=250, blank=True)
    skill_level = models.CharField(max_length=20, choices=[
        ('beginner', 'Новичок'),
        ('middle', 'Средний'),
        ('pro', 'Профессионал'),
    ], default='beginner')
    availability = models.CharField(max_length=50, choices=[
        ('morning', 'утром'),
        ('evening', 'вечером'),
        ('weekend', 'выходные'),
        ('free_now', 'сейчас свободен')
    ], blank=True)
    is_looking_for_company = models.BooleanField(default=False)
    availability_time = models.TimeField(blank=True, null=True)
    activity_type = models.CharField(max_length=50, choices=[
        ('online', 'Онлайн'),
        ('offline', 'Офлайн'),
        ('both', 'Оба варианта'),
    ], default='both')
    age = models.PositiveIntegerField(
        validators=[MinValueValidator(10), MaxValueValidator(100)],
        null=True,
        blank=True
    )
    gender = models.CharField(
        max_length=10,
        choices=[
            ('male', 'Мужской'),
            ('female', 'Женский'),
        ],
        blank=True
    )

    hobbies = models.ManyToManyField(Hobby, blank=True)

    last_seen = models.DateTimeField(
        default=timezone.now
    )

    def get_rating(self):
        avg = Rating.objects.filter(to_user=self.user).aggregate(avg=Avg('value'))['avg']
        return round(avg, 2) if avg else 0

    def get_reviews_count(self):
        return Rating.objects.filter(to_user=self.user).count()

    def __str__(self):
        return self.user.username

class ProfilePhoto(models.Model):
    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='photos'
    )

    image = models.ImageField(
        upload_to='profile_photos/'
    )

    description = models.CharField(
        max_length=250,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f'Фото профиля {self.profile.user.username}'