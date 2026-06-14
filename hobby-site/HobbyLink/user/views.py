from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login
from .models import Profile, Hobby


def index(request):
    return render(request, 'user/hello.html')


def login_page(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        if not username or not password:
            return render(request, 'user/log_st.html', {
                'error': 'Введите логин и пароль'
            })

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('hi')

        return render(request, 'user/log_st.html', {
            'error': 'Неверный логин или пароль'
        })

    return render(request, 'user/log_st.html')


def register_page(request):
    hobbies = Hobby.objects.all()

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        description = request.POST.get('description', '').strip()
        location = request.POST.get('location', '').strip()
        city = request.POST.get('city', '').strip()
        district = request.POST.get('district', '').strip()
        street = request.POST.get('street', '').strip()
        image = request.FILES.get('image')

        gender = request.POST.get('gender', '').strip()
        age = request.POST.get('age')
        activity_type = request.POST.get('activity_type', 'both')
        skill_level = request.POST.get('skill_level', 'beginner')
        availability = request.POST.get('availability', '').strip()
        availability_time = request.POST.get('availability_time')
        selected_hobbies = request.POST.getlist('hobbies')
        custom_hobby = request.POST.get('custom_hobby', '').strip()

        if not username or not password:
            return render(request, 'user/reg_st.html', {
                'error': 'Логин и пароль обязательны',
                'hobbies': hobbies
            })

        if User.objects.filter(username=username).exists():
            return render(request, 'user/reg_st.html', {
                'error': 'Пользователь с таким логином уже существует',
                'hobbies': hobbies
            })

        user = User.objects.create_user(
            username=username,
            password=password
        )

        profile = Profile.objects.create(
            user=user,
            description=description,
            location=location,
            city=city,
            district=district,
            street=street,
            image=image,
            gender=gender,
            age=age if age else None,
            activity_type=activity_type,
            skill_level=skill_level,
            availability=availability,
            availability_time=availability_time if availability_time else None,
            custom_hobby = custom_hobby
        )

        profile.hobbies.set(selected_hobbies)

        return redirect('login')

    return render(request, 'user/reg_st.html', {'hobbies': hobbies})