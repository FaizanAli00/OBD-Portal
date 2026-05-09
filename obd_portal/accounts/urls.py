from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('check-email/', views.check_email_view, name='check_email'),

    # Mechanic Module
    path('mechanic/dashboard/', views.mechanic_dashboard_view, name='mechanic_dashboard'),
    path('mechanic/profile/', views.mechanic_profile_view, name='mechanic_profile'),

     # Add Car
    path('cars/add/', views.add_car_view, name='add_car'),

    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),
    path('reset-password/', views.reset_password, name='reset_password'),
    path('resend-otp/', views.resend_otp, name='resend_otp'),

    path('driver-query/', views.driver_query, name='driver_query'),
    path('diagnosis-history/', views.diagnosis_history, name='diagnosis_history'),
    path('delete-history/<int:id>/', views.delete_history, name='delete_history'),
    path('download-report/<int:id>/', views.download_report, name='download_report'),
    path('health-check/',views.health_check,name='health_check'),
]
