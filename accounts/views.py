from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from appointments.models import Appointment
from .forms import (
    DoctorRegistrationForm,
    LoginForm,
    PatientProfileForm,
    PatientRegistrationForm,
)


def _redirect_for_role(user):
    if hasattr(user, 'doctor_profile'):
        return redirect('doctors:dashboard')
    if hasattr(user, 'patient_profile'):
        return redirect('accounts:dashboard')
    if user.is_staff or user.is_superuser:
        return redirect('admin:index')
    return redirect('doctors:home')


def patient_register(request):
    if request.user.is_authenticated:
        return _redirect_for_role(request.user)

    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            patient = form.save()
            login(request, patient.user)
            messages.success(
                request,
                f'Welcome to Doctor Finder, {patient.full_name}! Your patient account is ready.',
            )
            return redirect('accounts:dashboard')
        messages.error(request, 'Please correct the errors below to complete your registration.')
    else:
        form = PatientRegistrationForm()

    return render(request, 'accounts/register.html', {
        'form': form,
        'role': 'patient',
    })


def doctor_register(request):
    if request.user.is_authenticated:
        return _redirect_for_role(request.user)

    if request.method == 'POST':
        form = DoctorRegistrationForm(request.POST)
        if form.is_valid():
            doctor = form.save()
            login(request, doctor.user)
            messages.success(
                request,
                f'Welcome, {doctor.full_name}! Your doctor profile is now live.',
            )
            return redirect('doctors:dashboard')
        messages.error(request, 'Please correct the errors below to register your doctor profile.')
    else:
        form = DoctorRegistrationForm()

    return render(request, 'accounts/register.html', {
        'form': form,
        'role': 'doctor',
    })


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_for_role(request.user)

    next_url = request.POST.get('next') or request.GET.get('next', '')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username'].strip()
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                name = user.get_full_name().strip() or user.username
                messages.success(request, f'Welcome back, {name}!')
                if next_url and url_has_allowed_host_and_scheme(
                    url=next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(next_url)
                return _redirect_for_role(user)
            messages.error(request, 'Invalid username or password. Please try again.')
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {
        'form': form,
        'next': next_url,
    })


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('doctors:home')


@login_required
def patient_dashboard(request):
    if not hasattr(request.user, 'patient_profile'):
        if hasattr(request.user, 'doctor_profile'):
            return redirect('doctors:dashboard')
        if request.user.is_staff or request.user.is_superuser:
            messages.info(request, 'Admin accounts can manage users and records in the Admin Panel.')
            return redirect('admin:index')
        messages.error(request, 'This account does not have a patient profile.')
        return redirect('doctors:home')

    patient = request.user.patient_profile

    if request.method == 'POST':
        profile_form = PatientProfileForm(request.POST, instance=patient)
        if profile_form.is_valid():
            profile_form.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('accounts:dashboard')
        messages.error(request, 'Please fix the errors in your profile details.')
    else:
        profile_form = PatientProfileForm(instance=patient)

    appointments_qs = patient.appointments.select_related('doctor', 'doctor__user')
    today = timezone.localdate()

    upcoming_appointments = appointments_qs.filter(
        appointment_date__gte=today,
        status__in=[Appointment.STATUS_PENDING, Appointment.STATUS_CONFIRMED],
    ).order_by('appointment_date', 'appointment_time')[:5]

    recent_appointments = appointments_qs[:5]

    stats = {
        'total': appointments_qs.count(),
        'pending': appointments_qs.filter(status=Appointment.STATUS_PENDING).count(),
        'confirmed': appointments_qs.filter(status=Appointment.STATUS_CONFIRMED).count(),
        'completed': appointments_qs.filter(status=Appointment.STATUS_COMPLETED).count(),
    }

    return render(request, 'accounts/dashboard.html', {
        'patient': patient,
        'profile_form': profile_form,
        'upcoming_appointments': upcoming_appointments,
        'recent_appointments': recent_appointments,
        'stats': stats,
    })
