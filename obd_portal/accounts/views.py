from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from .forms import SignupForm, LoginForm, MechanicProfileForm, CarForm
from .models import SignupUser, Mechanic, Car, LiveData
import random
from django.core.mail import send_mail
from django.conf import settings
from datetime import datetime, timedelta
from groq import Groq
from django.conf import settings
from .models import DriverQuery, Mechanic
from django.utils import timezone
from django.http import HttpResponse
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from io import BytesIO
import pickle
import os
import pandas as pd

BASE_DIR = settings.BASE_DIR

vectorizer = pickle.load(open(os.path.join(BASE_DIR, "vectorizer.pkl"), "rb"))
severity_model = pickle.load(open(os.path.join(BASE_DIR, "severity_model.pkl"), "rb"))
min_model = pickle.load(open(os.path.join(BASE_DIR, "min_model.pkl"), "rb"))
max_model = pickle.load(open(os.path.join(BASE_DIR, "max_model.pkl"), "rb"))
dataset = pd.read_csv(
    os.path.join(BASE_DIR, "pakistan_car_ai_dataset_large.csv")
)

client = Groq(api_key=settings.GROQ_API_KEY)

def signup_view(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            username = form.cleaned_data['username']
            raw_password = form.cleaned_data['password']
            role = form.cleaned_data['role']


            if SignupUser.objects.filter(email=email).exists():
                messages.error(request, "Email already registered.")
            else:
   
                SignupUser.objects.create(
                    email=email,
                    username=username,
                    password=raw_password,
                    role=role,
                )
                messages.success(request, "Account created. Please login.")
                return redirect('login')

    else:
        form = SignupForm()

    return render(request, 'accounts/signup.html', {'form': form})


def login_view(request):

    if request.method == 'POST':

        form = LoginForm(request.POST)

        if form.is_valid():

            email = form.cleaned_data['email']

            raw_password = form.cleaned_data['password']

            try:

                user = SignupUser.objects.get(email=email)

                # Password Check
                if raw_password == user.password:

                    request.session['user_email'] = user.email
                    request.session['user_name'] = user.username
                    request.session['user_role'] = user.role

                    # Redirect based on role
                    if user.role.lower() == 'mechanic':

                        return redirect('mechanic_dashboard')

                    else:

                        return redirect('dashboard')

                else:

                    messages.error(
                        request,
                        "Invalid email or password."
                    )

            except SignupUser.DoesNotExist:

                messages.error(
                    request,
                    "Invalid email or password."
                )

    else:

        form = LoginForm()

    return render(
        request,
        'accounts/login.html',
        {
            'form': form
        }
    )


def logout_view(request):
    request.session.flush()
    return redirect('login')


def dashboard_view(request):
    if 'user_email' not in request.session:
        return redirect('login')
    # get owner email
    email = request.session['user_email']
    # get total cars of owner
    cars = list(Car.objects.filter(email=email))

    if not cars:
        return render(request, 'accounts/dashboard.html', {
            'cars': [],
            'current_car': None,
            'current_live': None,
        })
    # get reg_no
    reg_nos = [c.reg_no for c in cars]
    live_rows = LiveData.objects.filter(reg_no__in=reg_nos)

    # reg_no -> LiveData row
    live_map = {row.reg_no: row for row in live_rows}

    # live to each car (car.live can be None)
    for c in cars:
        c.live = live_map.get(c.reg_no)


    current_car = cars[0]
    current_live = getattr(current_car, 'live', None)

    return render(request, 'accounts/dashboard.html', {
        'cars': cars,
        'current_car': current_car,
        'current_live': current_live,
    })


def mechanic_dashboard_view(request):

    if 'user_email' not in request.session:
        return redirect('login')

    if request.session.get('user_role', '').lower() != 'mechanic':
        return redirect('dashboard')

    email = request.session['user_email']
    username = request.session['user_name']

    # Get mechanic
    mechanic, created = Mechanic.objects.get_or_create(
        email=email,
        defaults={
            'username': username,
            'years_experience': 0,
            'cars_attached': 0,
            'available': True,
        }
    )

    # Cars attached to mechanic
    cars = Car.objects.filter(mechanic_email=email)

    # Attach live OBD data to every car
    for car in cars:

        try:

            obd = LiveData.objects.get(reg_no=car.reg_no)

            car.live_temp = obd.temperature
            car.live_fuel = obd.fuel_level
            car.live_battery = obd.battery
            car.live_rpm = obd.rpms

            # HEALTH STATUS
            if obd.temperature >= 100:

                car.health = "Critical"

            elif obd.temperature >= 90:

                car.health = "Warning"

            else:

                car.health = "Good"

        except LiveData.DoesNotExist:

            car.live_temp = "N/A"
            car.live_fuel = "N/A"
            car.live_battery = "N/A"
            car.live_rpm = "N/A"
            car.health = "Unknown"

    return render(request, 'accounts/mechanic_dashboard.html', {
        'mechanic': mechanic,
        'cars': cars,
    })


def mechanic_profile_view(request):
    if 'user_email' not in request.session:
        return redirect('login')

    if request.session.get('user_role', '').lower() != 'mechanic':
        return redirect('dashboard')

    email = request.session['user_email']
    username = request.session['user_name']

    mechanic, created = Mechanic.objects.get_or_create(
        email=email,
        defaults={
            'username': username,
            'years_experience': 0,
            'cars_attached': 0,
            'available': True,
        }
    )

    if request.method == 'POST':
        form = MechanicProfileForm(request.POST)
        if form.is_valid():
            mechanic.years_experience = form.cleaned_data['years_experience']
            mechanic.save()
            messages.success(request, "Profile updated.")
            return redirect('mechanic_dashboard')
    else:
        form = MechanicProfileForm(initial={
            'years_experience': mechanic.years_experience
        })

    return render(request, 'accounts/mechanic_profile.html', {
        'form': form,
        'mechanic': mechanic,
    })



def add_car_view(request):
    if 'user_email' not in request.session:
        return redirect('login')

    role = request.session.get('user_role', '').lower()
    if role != 'owner':
        return redirect('dashboard')

    owner_email = request.session['user_email']

    # only mechanics that are still available
    available_mechanics = Mechanic.objects.filter(available=True)

    if request.method == 'POST':
        form = CarForm(request.POST)
        if form.is_valid():
            reg_no = form.cleaned_data['reg_no']
            mechanic_email = form.cleaned_data['mechanic_email']

            # prevent duplicate reg_no
            if Car.objects.filter(reg_no=reg_no).exists():
                messages.error(request, "A car with this registration already exists.")
            else:
                # get mechanic and check availability
                try:
                    mechanic = Mechanic.objects.get(email=mechanic_email)
                except Mechanic.DoesNotExist:
                    messages.error(request, "Selected mechanic does not exist.")
                    return redirect('add_car')

                if not mechanic.available:
                    messages.error(request, "This mechanic is not available.")
                    return redirect('add_car')

                
                Car.objects.create(
                    reg_no=reg_no,
                    email=owner_email,
                    mechanic_email=mechanic_email,
                    car_maker=form.cleaned_data['car_maker'],
                    car_name=form.cleaned_data['car_name'],
                    car_model=form.cleaned_data['car_model'],
                    year=form.cleaned_data['year'],
                )

                # update mechanic workload
                mechanic.cars_attached += 1
                if mechanic.cars_attached >= 7:
                    mechanic.available = False
                mechanic.save()

                messages.success(request, "Car added and mechanic attached successfully.")
                return redirect('dashboard')
    else:
        form = CarForm()

    return render(request, 'accounts/add_car.html', {
        'form': form,
        'mechanics': available_mechanics,
    })

def check_email_view(request):
    email = request.GET.get('email', '')
    exists = False
    if email:
        exists = SignupUser.objects.filter(email=email).exists()
    return JsonResponse({'exists': exists})



def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get('email')

        try:
            user = SignupUser.objects.get(email=email)
        except SignupUser.DoesNotExist:
            return render(request, 'accounts/forgot_password.html', {
                'error': 'Email not found'
            })

        otp = str(random.randint(100000, 999999))

        # store otp
        request.session['reset_email'] = email
        request.session['reset_otp'] = otp
        request.session['otp_expiry'] = (datetime.now() + timedelta(minutes=5)).timestamp()

        send_mail(
            'Password Reset OTP',
            f'Your OTP is: {otp}\nValid for 5 minutes.',
            settings.EMAIL_HOST_USER,
            [email],
            fail_silently=False,
        )

        return redirect('verify_otp')

    return render(request, 'accounts/forgot_password.html')


def verify_otp(request):
    if request.method == "POST":
        otp = request.POST.get('otp')

        saved_otp = request.session.get('reset_otp')
        expiry = request.session.get('otp_expiry')

        # check expiry
        if not expiry or datetime.now().timestamp() > expiry:
            return render(request, 'accounts/verify_otp.html', {
                'error': 'OTP expired. Please resend OTP.',
                'expired': True
            })

        if otp == saved_otp:
            return redirect('reset_password')
        else:
            return render(request, 'accounts/verify_otp.html', {
                'error': 'Invalid OTP'
            })

    return render(request, 'accounts/verify_otp.html')


def resend_otp(request):
    email = request.session.get('reset_email')

    if not email:
        return redirect('forgot_password')

    otp = str(random.randint(100000, 999999))

    request.session['reset_otp'] = otp
    request.session['otp_expiry'] = (datetime.now() + timedelta(minutes=5)).timestamp()

    send_mail(
        'Password Reset OTP',
        f'Your new OTP is: {otp}\nValid for 5 minutes.',
        settings.EMAIL_HOST_USER,
        [email],
        fail_silently=False,
    )

    return redirect('verify_otp')

def reset_password(request):
    if request.method == "POST":
        password = request.POST.get('password')
        email = request.session.get('reset_email')

        user = SignupUser.objects.get(email=email)
        user.password = password
        user.save()

        request.session.flush()

        return redirect('login')

    return render(request, 'accounts/reset_password.html')


def driver_query(request):

    my_model_output = None
    groq_output = None
    mechanics = []

    if 'user_email' not in request.session:
        return redirect('login')

    cars = Car.objects.filter(email=request.session['user_email'])

    if request.method == "POST":

        query = request.POST.get("query")
        reg_no = request.POST.get("reg_no")

        selected_car = Car.objects.get(reg_no=reg_no)

        # =========================
        # YOUR ML MODEL
        # =========================

        X = vectorizer.transform([
            f"{query.lower()} {selected_car.car_maker.lower()} {selected_car.car_name.lower()}"
        ])

        severity = severity_model.predict(X)[0]

        min_cost = int(min_model.predict(X)[0])

        max_cost = int(max_model.predict(X)[0])

        # =========================
        # FIND MATCH IN DATASET
        # =========================

        match = dataset[
            (dataset["problem"].str.lower() == query.lower()) &
            (dataset["car_maker"].str.lower() == selected_car.car_maker.lower()) &
            (dataset["car_model"].str.lower() == selected_car.car_name.lower())
        ]

        if not match.empty:

            causes = match.iloc[0]["possible_causes"]

            solution = match.iloc[0]["solution"]

        else:

            causes = "No exact causes found"

            solution = "Visit mechanic for inspection"

        # =========================
        # FINAL ML OUTPUT
        # =========================

        my_model_output = f"""
Car: {selected_car.car_maker} {selected_car.car_name}

Possible Causes:
{causes}

Solution:
{solution}

Severity:
{severity.upper()}

Estimated Cost:
PKR {min_cost} - {max_cost}
"""

        # =========================
        # GROQ AI
        # =========================

        from groq import Groq
        from django.conf import settings

        client = Groq(api_key=settings.GROQ_API_KEY)

        prompt = f"""
You are a Pakistan automobile diagnosis expert.

Car:
{selected_car.car_maker} {selected_car.car_name}

Problem:
{query}

Give:
1. Possible causes
2. Solution
3. Estimated repair cost in Pakistan
"""

        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        groq_output = response.choices[0].message.content

        # =========================
        # SAVE HISTORY
        # =========================

        DriverQuery.objects.create(
            user_email=request.session['user_email'],
            reg_no=reg_no,
            query=query,
            ai_response=groq_output
        )

        mechanics = Mechanic.objects.filter(available=True)

    return render(request, "accounts/driver_query.html", {
        "cars": cars,
        "my_model_output": my_model_output,
        "groq_output": groq_output,
        "mechanics": mechanics
    })

def diagnosis_history(request):
    if 'user_email' not in request.session:
        return redirect('login')

    user_email = request.session['user_email']
    search = request.GET.get('search', '')

    history = DriverQuery.objects.filter(user_email=user_email)

    if search:
        history = history.filter(
            Q(reg_no__icontains=search) |
            Q(query__icontains=search) |
            Q(ai_response__icontains=search)
        )

    history = history.order_by('-created_at')

    return render(request, 'accounts/diagnosis_history.html', {
        'history': history,
        'search': search
    })


def delete_history(request, id):
    if 'user_email' not in request.session:
        return redirect('login')

    item = get_object_or_404(
        DriverQuery,
        id=id,
        user_email=request.session['user_email']
    )

    item.delete()

    return redirect('diagnosis_history')




def download_report(request, id):

    if 'user_email' not in request.session:
        return redirect('login')

    item = DriverQuery.objects.get(
        id=id,
        user_email=request.session['user_email']
    )

    buffer = BytesIO()

    pdf = SimpleDocTemplate(buffer)
    styles = getSampleStyleSheet()

    story = []

    story.append(Paragraph("OBD Portal - AI Diagnosis Report", styles['Title']))
    story.append(Spacer(1, 20))

    story.append(Paragraph(f"Vehicle: {item.reg_no}", styles['Normal']))
    story.append(Paragraph(f"Date: {item.created_at}", styles['Normal']))
    story.append(Spacer(1, 15))

    story.append(Paragraph("Problem:", styles['Heading2']))
    story.append(Paragraph(item.query, styles['Normal']))
    story.append(Spacer(1, 15))

    story.append(Paragraph("AI Diagnosis:", styles['Heading2']))
    story.append(Paragraph(item.ai_response.replace('\n', '<br/>'), styles['Normal']))

    pdf.build(story)

    buffer.seek(0)

    return HttpResponse(
        buffer,
        content_type='application/pdf',
        headers={
            'Content-Disposition':
            f'attachment; filename="diagnosis_{item.reg_no}.pdf"'
        }
    )
def health_check(request):

    if 'user_email' not in request.session:
        return redirect('login')

    email = request.session['user_email']

    cars = Car.objects.filter(email=email)

    for car in cars:

        alerts = []

        try:

            live = LiveData.objects.get(reg_no=car.reg_no)

            car.temp = live.temperature
            car.fuel = live.fuel_level
            car.battery = live.battery
            car.rpm = live.rpms

            # ENGINE TEMP
            if live.temperature >= 100:

                alerts.append("🚨 Engine Overheating")

            elif live.temperature >= 90:

                alerts.append("⚠ Engine Temperature High")

            # BATTERY
            if live.battery < 11.5:

                alerts.append("🔋 Weak Battery")

            # FUEL
            if live.fuel_level < 15:

                alerts.append("⛽ Low Fuel Level")

            # RPM
            if live.rpms > 5000:

                alerts.append("⚠ High RPM Detected")

            # HEALTH STATUS
            if len(alerts) == 0:

                car.health = "Healthy"

                alerts.append("✅ Vehicle Running Fine")

            else:

                car.health = "Problem"

            car.alerts = alerts

        except LiveData.DoesNotExist:

            car.temp = "N/A"
            car.fuel = "N/A"
            car.battery = "N/A"
            car.rpm = "N/A"

            car.health = "Unknown"

            car.alerts = ["No live data available"]

    return render(
        request,
        'accounts/health_check.html',
        {
            'cars': cars
        }
    )