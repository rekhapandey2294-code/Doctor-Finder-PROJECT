from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Appointment


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['appointment_date', 'appointment_time', 'reason']
        widgets = {
            'appointment_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
            'appointment_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
            }),
            'reason': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe your symptoms or reason for consultation...',
            }),
        }
        labels = {
            'appointment_date': 'Preferred Date',
            'appointment_time': 'Preferred Time',
            'reason': 'Reason for Visit / Symptoms',
        }

    def __init__(self, *args, doctor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.doctor = doctor
        today_str = timezone.localdate().isoformat()
        self.fields['appointment_date'].widget.attrs['min'] = today_str

    def clean_appointment_date(self):
        appt_date = self.cleaned_data['appointment_date']
        if appt_date < timezone.localdate():
            raise ValidationError('Appointment date cannot be in the past.')
        return appt_date

    def clean_reason(self):
        reason = self.cleaned_data['reason'].strip()
        if len(reason) < 5:
            raise ValidationError('Please provide a brief reason for your visit (at least 5 characters).')
        return reason

    def clean(self):
        cleaned = super().clean()
        appt_date = cleaned.get('appointment_date')
        appt_time = cleaned.get('appointment_time')

        if appt_date and appt_time:
            now = timezone.localtime()
            if appt_date == now.date() and appt_time <= now.time():
                self.add_error('appointment_time', 'Please select a future time for today.')

            if self.doctor:
                if not self.doctor.is_available:
                    raise ValidationError('This doctor is currently not accepting new appointments.')

                conflict = Appointment.objects.filter(
                    doctor=self.doctor,
                    appointment_date=appt_date,
                    appointment_time=appt_time,
                    status__in=[Appointment.STATUS_PENDING, Appointment.STATUS_CONFIRMED],
                ).exists()
                if conflict:
                    raise ValidationError(
                        'This time slot is already booked for the selected doctor. Please choose another time.'
                    )

        return cleaned
