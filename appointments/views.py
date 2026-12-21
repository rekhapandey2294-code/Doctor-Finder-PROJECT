from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from doctors.models import Doctor
from .forms import AppointmentForm
from .models import Appointment


@login_required
def book_appointment(request, doctor_id):
    if not hasattr(request.user, 'patient_profile'):
        if hasattr(request.user, 'doctor_profile'):
            messages.warning(
                request,
                'Doctor accounts cannot book patient appointments. Please use a patient account.',
            )
            return redirect('doctors:dashboard')
        messages.error(request, 'Please register or sign in as a patient to book an appointment.')
        return redirect('doctors:doctor_detail', pk=doctor_id)

    doctor = get_object_or_404(Doctor.objects.select_related('user'), pk=doctor_id)
    patient = request.user.patient_profile

    if not doctor.is_available:
        messages.warning(
            request,
            f'{doctor.full_name} is currently unavailable for new appointments.',
        )
        return redirect('doctors:doctor_detail', pk=doctor.pk)

    if request.method == 'POST':
        form = AppointmentForm(request.POST, doctor=doctor)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.patient = patient
            appointment.doctor = doctor
            appointment.status = Appointment.STATUS_PENDING
            try:
                appointment.save()
            except IntegrityError:
                form.add_error(
                    None,
                    'This time slot was just booked by another patient. Please choose a different time.',
                )
            else:
                messages.success(
                    request,
                    f'Appointment request sent to {doctor.full_name} for '
                    f'{appointment.appointment_date.strftime("%d %b %Y")} at '
                    f'{appointment.appointment_time.strftime("%I:%M %p")}.',
                )
                return redirect('appointments:my_appointments')
        else:
            messages.error(request, 'Please review the form errors and try again.')
    else:
        form = AppointmentForm(doctor=doctor)

    today = timezone.localdate()
    booked_slots = (
        Appointment.objects.filter(
            doctor=doctor,
            appointment_date__gte=today,
            status__in=[Appointment.STATUS_PENDING, Appointment.STATUS_CONFIRMED],
        )
        .values('appointment_date', 'appointment_time')
        .order_by('appointment_date', 'appointment_time')[:8]
    )

    return render(request, 'appointments/book_appointment.html', {
        'doctor': doctor,
        'patient': patient,
        'form': form,
        'booked_slots': booked_slots,
    })


@login_required
def my_appointments(request):
    if not hasattr(request.user, 'patient_profile'):
        if hasattr(request.user, 'doctor_profile'):
            return redirect('doctors:dashboard')
        messages.error(request, 'Only patient accounts have an appointment history.')
        return redirect('doctors:home')

    patient = request.user.patient_profile
    status_filter = request.GET.get('status', 'all').strip().lower()
    valid_statuses = {choice[0] for choice in Appointment.STATUS_CHOICES}

    all_appointments = patient.appointments.select_related('doctor', 'doctor__user')
    if status_filter in valid_statuses:
        appointments = all_appointments.filter(status=status_filter)
    else:
        status_filter = 'all'
        appointments = all_appointments

    counts = {
        'all': all_appointments.count(),
        'pending': all_appointments.filter(status=Appointment.STATUS_PENDING).count(),
        'confirmed': all_appointments.filter(status=Appointment.STATUS_CONFIRMED).count(),
        'completed': all_appointments.filter(status=Appointment.STATUS_COMPLETED).count(),
        'cancelled': all_appointments.filter(status=Appointment.STATUS_CANCELLED).count(),
        'rejected': all_appointments.filter(status=Appointment.STATUS_REJECTED).count(),
    }

    return render(request, 'appointments/my_appointments.html', {
        'appointments': appointments,
        'status_filter': status_filter,
        'counts': counts,
    })


@login_required
@require_POST
def cancel_appointment(request, pk):
    if not hasattr(request.user, 'patient_profile'):
        raise PermissionDenied('Only patients can cancel their appointments.')

    patient = request.user.patient_profile
    # Strict ownership enforcement: patients can only cancel their own appointments
    appointment = get_object_or_404(Appointment, pk=pk, patient=patient)

    if not appointment.can_cancel:
        messages.warning(
            request,
            'This appointment can no longer be cancelled because it is already completed, rejected, cancelled, or in the past.',
        )
        return redirect('appointments:my_appointments')

    appointment.status = Appointment.STATUS_CANCELLED
    appointment.save(update_fields=['status', 'updated_at'])
    messages.success(
        request,
        f'Your appointment with {appointment.doctor.full_name} on '
        f'{appointment.appointment_date.strftime("%d %b %Y")} has been cancelled.',
    )
    return redirect('appointments:my_appointments')
