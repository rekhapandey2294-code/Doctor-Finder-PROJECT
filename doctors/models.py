from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Doctor(models.Model):
    SPECIALIZATION_CHOICES = [
        ('General Physician', 'General Physician'),
        ('Cardiologist', 'Cardiologist'),
        ('Dermatologist', 'Dermatologist'),
        ('Neurologist', 'Neurologist'),
        ('Orthopedic', 'Orthopedic'),
        ('Pediatrician', 'Pediatrician'),
        ('Gynecologist', 'Gynecologist'),
        ('Ophthalmologist', 'Ophthalmologist'),
        ('ENT Specialist', 'ENT Specialist'),
        ('Psychiatrist', 'Psychiatrist'),
        ('Dentist', 'Dentist'),
        ('Pulmonologist', 'Pulmonologist'),
        ('Gastroenterologist', 'Gastroenterologist'),
        ('Endocrinologist', 'Endocrinologist'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='doctor_profile',
    )
    specialization = models.CharField(
        max_length=100,
        choices=SPECIALIZATION_CHOICES,
        default='General Physician',
    )
    qualification = models.CharField(max_length=150)
    experience = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(70)],
        help_text='Years of medical experience',
    )
    consultation_fee = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('1.00'))],
        help_text='Consultation fee in INR',
    )
    phone = models.CharField(max_length=20, blank=True)
    clinic_name = models.CharField(max_length=150, blank=True)
    clinic_address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    available_days = models.CharField(max_length=150, default='Mon - Sat')
    available_time = models.CharField(max_length=100, default='09:00 AM - 05:00 PM')
    bio = models.TextField(blank=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['user__first_name', 'user__last_name', 'user__username']
        verbose_name = 'Doctor'
        verbose_name_plural = 'Doctors'

    def __str__(self):
        return f"{self.full_name} — {self.specialization}"

    @property
    def display_name(self):
        name = self.user.get_full_name().strip()
        return name if name else self.user.username

    @property
    def full_name(self):
        name = self.display_name
        if name.lower().startswith('dr.'):
            return name
        return f"Dr. {name}"

    @property
    def initials(self):
        parts = self.display_name.replace('Dr.', '').strip().split()
        if len(parts) >= 2:
            return f"{parts[0][0]}{parts[-1][0]}".upper()
        if parts:
            return parts[0][:2].upper()
        return 'DR'
