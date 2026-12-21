from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import Patient
from appointments.models import Appointment
from .forms import DoctorProfileForm
from .models import Doctor


def home(request):
    featured_doctors = (
        Doctor.objects.select_related('user')
        .filter(is_available=True)
        .order_by('-experience', 'consultation_fee')[:6]
    )

    spec_counts = (
        Doctor.objects.values('specialization')
        .annotate(count=Count('id'))
        .order_by('-count', 'specialization')[:8]
    )

    stats = {
        'doctors': Doctor.objects.count(),
        'patients': Patient.objects.count(),
        'appointments': Appointment.objects.count(),
        'specializations': len(Doctor.SPECIALIZATION_CHOICES),
    }

    return render(request, 'home.html', {
        'featured_doctors': featured_doctors,
        'specializations': [choice[0] for choice in Doctor.SPECIALIZATION_CHOICES],
        'spec_counts': spec_counts,
        'stats': stats,
    })


def doctor_list(request):
    doctors = Doctor.objects.select_related('user').all()

    query = request.GET.get('q', '').strip()
    specialization = request.GET.get('specialization', '').strip()
    city = request.GET.get('city', '').strip()
    availability = request.GET.get('availability', '').strip()
    sort_by = request.GET.get('sort', 'name').strip()

    if query:
        doctors = doctors.filter(
            Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
            | Q(user__username__icontains=query)
            | Q(specialization__icontains=query)
            | Q(qualification__icontains=query)
            | Q(clinic_name__icontains=query)
            | Q(city__icontains=query)
        )

    if specialization:
        doctors = doctors.filter(specialization__iexact=specialization)

    if city:
        doctors = doctors.filter(city__icontains=city)

    if availability == 'available':
        doctors = doctors.filter(is_available=True)

    sort_map = {
        'name': ('user__first_name', 'user__last_name'),
        'experience': ('-experience', 'user__first_name'),
        'fee_low': ('consultation_fee', 'user__first_name'),
        'fee_high': ('-consultation_fee', 'user__first_name'),
    }
    doctors = doctors.order_by(*sort_map.get(sort_by, sort_map['name']))

    cities = (
        Doctor.objects.exclude(city='')
        .values_list('city', flat=True)
        .distinct()
        .order_by('city')
    )

    return render(request, 'doctors/doctor_list.html', {
        'doctors': doctors,
        'specializations': [choice[0] for choice in Doctor.SPECIALIZATION_CHOICES],
        'cities': cities,
        'query': query,
        'selected_specialization': specialization,
        'selected_city': city,
        'availability': availability,
        'sort_by': sort_by,
        'total_count': doctors.count(),
    })


def doctor_detail(request, pk):
    doctor = get_object_or_404(Doctor.objects.select_related('user'), pk=pk)
    today = timezone.localdate()

    # Show only date/time slots already reserved (no private patient details exposed)
    booked_slots = (
        Appointment.objects.filter(
            doctor=doctor,
            appointment_date__gte=today,
            status__in=[Appointment.STATUS_PENDING, Appointment.STATUS_CONFIRMED],
        )
        .values('appointment_date', 'appointment_time')
        .order_by('appointment_date', 'appointment_time')[:8]
    )

    can_book = (
        doctor.is_available
        and (not request.user.is_authenticated or hasattr(request.user, 'patient_profile'))
    )
    is_owner = request.user.is_authenticated and hasattr(request.user, 'doctor_profile') and request.user.doctor_profile.pk == doctor.pk

    return render(request, 'doctors/doctor_detail.html', {
        'doctor': doctor,
        'booked_slots': booked_slots,
        'can_book': can_book,
        'is_owner': is_owner,
    })


@login_required
def doctor_dashboard(request):
    if not hasattr(request.user, 'doctor_profile'):
        messages.error(request, 'Access restricted. Please sign in with a doctor account to view the Doctor Dashboard.')
        if hasattr(request.user, 'patient_profile'):
            return redirect('accounts:dashboard')
        return redirect('doctors:home')

    doctor = request.user.doctor_profile

    if request.method == 'POST':
        profile_form = DoctorProfileForm(request.POST, instance=doctor)
        if profile_form.is_valid():
            profile_form.save()
            messages.success(request, 'Your doctor profile has been updated successfully.')
            return redirect('doctors:dashboard')
        messages.error(request, 'Please correct the errors in your profile form.')
    else:
        profile_form = DoctorProfileForm(instance=doctor)

    status_filter = request.GET.get('status', 'all').strip().lower()
    valid_statuses = {choice[0] for choice in Appointment.STATUS_CHOICES}

    all_appointments = doctor.appointments.select_related('patient', 'patient__user')
    if status_filter in valid_statuses:
        appointments = all_appointments.filter(status=status_filter)
    else:
        status_filter = 'all'
        appointments = all_appointments

    stats = {
        'total': all_appointments.count(),
        'pending': all_appointments.filter(status=Appointment.STATUS_PENDING).count(),
        'confirmed': all_appointments.filter(status=Appointment.STATUS_CONFIRMED).count(),
        'completed': all_appointments.filter(status=Appointment.STATUS_COMPLETED).count(),
        'rejected': all_appointments.filter(status=Appointment.STATUS_REJECTED).count(),
    }

    return render(request, 'doctors/dashboard.html', {
        'doctor': doctor,
        'profile_form': profile_form,
        'appointments': appointments,
        'status_filter': status_filter,
        'stats': stats,
    })


@login_required
@require_POST
def update_appointment_status(request, pk):
    if not hasattr(request.user, 'doctor_profile'):
        raise PermissionDenied('Only doctors can update appointment status.')

    doctor = request.user.doctor_profile
    # Strict ownership enforcement: a doctor can only touch their own appointments
    appointment = get_object_or_404(Appointment, pk=pk, doctor=doctor)

    action = request.POST.get('action', '').strip().lower()
    notes = request.POST.get('notes', '').strip()

    allowed_transitions = {
        'confirm': (
            {Appointment.STATUS_PENDING},
            Appointment.STATUS_CONFIRMED,
            f'Appointment with {appointment.patient.full_name} has been confirmed.',
        ),
        'reject': (
            {Appointment.STATUS_PENDING, Appointment.STATUS_CONFIRMED},
            Appointment.STATUS_REJECTED,
            f'Appointment with {appointment.patient.full_name} has been rejected.',
        ),
        'complete': (
            {Appointment.STATUS_CONFIRMED},
            Appointment.STATUS_COMPLETED,
            f'Appointment with {appointment.patient.full_name} marked as completed.',
        ),
    }

    if action not in allowed_transitions:
        messages.error(request, 'Invalid appointment action requested.')
        return redirect('doctors:dashboard')

    valid_from, new_status, success_msg = allowed_transitions[action]
    if appointment.status not in valid_from:
        messages.warning(
            request,
            f'Cannot perform "{action}" on an appointment that is currently {appointment.get_status_display()}.',
        )
        return redirect('doctors:dashboard')

    appointment.status = new_status
    if notes:
        appointment.notes = notes
    appointment.save(update_fields=['status', 'notes', 'updated_at'])
    messages.success(request, success_msg)
    return redirect('doctors:dashboard')
