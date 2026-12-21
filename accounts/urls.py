from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.patient_register, name='register'),
    path('register/doctor/', views.doctor_register, name='doctor_register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.patient_dashboard, name='dashboard'),
]
