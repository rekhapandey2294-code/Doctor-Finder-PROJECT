from django.db import models
from django.db.models import Q
from django.utils import timezone

from accounts.models import Patient
from doctors.models import Doctor


class Appointment(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_REJECTED = 'rejected'
    STATUS_CANCELLED = 'cancelled'
    STATUS_COMPLETED = 'completed'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_CANCELLED, 'Cancelled'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    appointment_date = models.DateField()
    appointment_time = models.TimeField()
    reason = models.TextField(help_text='Symptoms or reason for visit')
    notes = models.TextField(blank=True, help_text='Optional notes from the doctor')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-appointment_date', '-appointment_time', '-created_at']
        verbose_name = 'Appointment'
        verbose_name_plural = 'Appointments'
        constraints = [
            models.UniqueConstraint(
                fields=['doctor', 'appointment_date', 'appointment_time'],
                condition=Q(status__in=['pending', 'confirmed']),
                name='unique_active_doctor_slot',
            )
        ]

    def __str__(self):
        return (
            f"{self.patient.full_name} with {self.doctor.full_name} "
            f"on {self.appointment_date} at {self.appointment_time.strftime('%I:%M %p')} ({self.status})"
        )

    @property
    def is_upcoming(self):
        now = timezone.localtime()
        if self.appointment_date > now.date():
            return True
        if self.appointment_date == now.date() and self.appointment_time >= now.time():
            return True
        return False

    @property
    def can_cancel(self):
        return self.status in (self.STATUS_PENDING, self.STATUS_CONFIRMED) and self.is_upcoming

    @property
    def status_badge_class(self):
        mapping = {
            self.STATUS_PENDING: 'bg-warning-subtle text-warning-emphasis border border-warning-subtle',
            self.STATUS_CONFIRMED: 'bg-success-subtle text-success-emphasis border border-success-subtle',
            self.STATUS_REJECTED: 'bg-danger-subtle text-danger-emphasis border border-danger-subtle',
            self.STATUS_CANCELLED: 'bg-secondary-subtle text-secondary-emphasis border border-secondary-subtle',
            self.STATUS_COMPLETED: 'bg-primary-subtle text-primary-emphasis border border-primary-subtle',
        }
        return mapping.get(self.status, 'bg-light text-dark')
