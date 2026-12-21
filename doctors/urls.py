from django.urls import path

from . import views

app_name = 'doctors'

urlpatterns = [
    path('', views.home, name='home'),
    path('doctors/', views.doctor_list, name='doctor_list'),
    path('doctors/<int:pk>/', views.doctor_detail, name='doctor_detail'),
    path('doctor/dashboard/', views.doctor_dashboard, name='dashboard'),
    path(
        'doctor/appointments/<int:pk>/action/',
        views.update_appointment_status,
        name='update_appointment_status',
    ),
]
