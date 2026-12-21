from django.urls import path

from . import views

app_name = 'appointments'

urlpatterns = [
    path('book/<int:doctor_id>/', views.book_appointment, name='book_appointment'),
    path('my-appointments/', views.my_appointments, name='my_appointments'),
    path('<int:pk>/cancel/', views.cancel_appointment, name='cancel_appointment'),
]
