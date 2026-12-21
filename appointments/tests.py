from datetime import time, timedelta
from decimal import Decimal

from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Patient
from doctors.models import Doctor
from .models import Appointment


class AppointmentsWorkflowAndSecurityTests(TestCase):
    def setUp(self):
        self.pat1_user = User.objects.create_user(
            username='patient1', email='p1@example.com', password='StrongPassword#2026',
            first_name='Asha', last_name='Rao',
        )
        self.patient1 = Patient.objects.create(user=self.pat1_user, phone='9800000001')

        self.pat2_user = User.objects.create_user(
            username='patient2', email='p2@example.com', password='StrongPassword#2026',
            first_name='Vikram', last_name='Sen',
        )
        self.patient2 = Patient.objects.create(user=self.pat2_user, phone='9800000002')

        self.doc1_user = User.objects.create_user(
            username='doctor1', email='d1@clinic.com', password='StrongPassword#2026',
            first_name='Anil', last_name='Kapoor',
        )
        self.doctor1 = Doctor.objects.create(
            user=self.doc1_user,
            specialization='General Physician',
            qualification='MBBS',
            experience=10,
            consultation_fee=Decimal('500.00'),
        )

        self.doc2_user = User.objects.create_user(
            username='doctor2', email='d2@clinic.com', password='StrongPassword#2026',
            first_name='Neha', last_name='Gupta',
        )
        self.doctor2 = Doctor.objects.create(
            user=self.doc2_user,
            specialization='Pediatrician',
            qualification='MBBS, MD',
            experience=7,
            consultation_fee=Decimal('650.00'),
        )

        self.future_date = timezone.localdate() + timedelta(days=3)

    def test_booking_validation_history_and_cancellation(self):
        self.client.login(username='patient1', password='StrongPassword#2026')

        # Book appointment page renders
        book_url = reverse('appointments:book_appointment', args=[self.doctor1.pk])
        get_resp = self.client.get(book_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertTemplateUsed(get_resp, 'appointments/book_appointment.html')

        # Reject past date
        past_date = timezone.localdate() - timedelta(days=2)
        bad_resp = self.client.post(book_url, {
            'appointment_date': past_date.isoformat(),
            'appointment_time': '10:30',
            'reason': 'Fever and headache for 2 days',
        })
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, 'cannot be in the past')

        # Valid booking succeeds
        ok_resp = self.client.post(book_url, {
            'appointment_date': self.future_date.isoformat(),
            'appointment_time': '10:30',
            'reason': 'Fever and headache for 2 days',
        })
        self.assertRedirects(ok_resp, reverse('appointments:my_appointments'))
        appt = Appointment.objects.get(patient=self.patient1, doctor=self.doctor1)
        self.assertEqual(appt.status, Appointment.STATUS_PENDING)

        # Duplicate slot is rejected
        dup_resp = self.client.post(book_url, {
            'appointment_date': self.future_date.isoformat(),
            'appointment_time': '10:30',
            'reason': 'Another checkup',
        })
        self.assertEqual(dup_resp.status_code, 200)
        self.assertContains(dup_resp, 'already booked')

        # History shows own appointment
        hist = self.client.get(reverse('appointments:my_appointments'))
        self.assertEqual(hist.status_code, 200)
        self.assertTemplateUsed(hist, 'appointments/my_appointments.html')
        self.assertContains(hist, 'Dr. Anil Kapoor')

        # Patient can cancel own appointment
        cancel_resp = self.client.post(reverse('appointments:cancel_appointment', args=[appt.pk]))
        self.assertRedirects(cancel_resp, reverse('appointments:my_appointments'))
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.STATUS_CANCELLED)

    def test_ownership_isolation_between_patients_and_doctors(self):
        appt = Appointment.objects.create(
            patient=self.patient1,
            doctor=self.doctor1,
            appointment_date=self.future_date,
            appointment_time=time(11, 0),
            reason='Routine annual checkup',
        )

        # Patient 2 cannot see or cancel Patient 1's appointment
        self.client.login(username='patient2', password='StrongPassword#2026')
        hist2 = self.client.get(reverse('appointments:my_appointments'))
        self.assertNotContains(hist2, 'Routine annual checkup')

        cancel_other = self.client.post(reverse('appointments:cancel_appointment', args=[appt.pk]))
        self.assertEqual(cancel_other.status_code, 404)
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.STATUS_PENDING)

        # Patient cannot confirm/reject appointment (403)
        pat_action = self.client.post(
            reverse('doctors:update_appointment_status', args=[appt.pk]),
            {'action': 'confirm'},
        )
        self.assertEqual(pat_action.status_code, 403)

        # Doctor 2 cannot confirm/reject Doctor 1's appointment (404)
        self.client.login(username='doctor2', password='StrongPassword#2026')
        doc2_action = self.client.post(
            reverse('doctors:update_appointment_status', args=[appt.pk]),
            {'action': 'confirm'},
        )
        self.assertEqual(doc2_action.status_code, 404)
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.STATUS_PENDING)

        # Doctor 1 CAN confirm their own appointment with a note
        self.client.login(username='doctor1', password='StrongPassword#2026')
        dash = self.client.get(reverse('doctors:dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, 'Asha Rao')

        confirm_resp = self.client.post(
            reverse('doctors:update_appointment_status', args=[appt.pk]),
            {'action': 'confirm', 'notes': 'Please bring previous blood test reports.'},
        )
        self.assertRedirects(confirm_resp, reverse('doctors:dashboard'))
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.STATUS_CONFIRMED)
        self.assertEqual(appt.notes, 'Please bring previous blood test reports.')

        # Doctor 1 can complete it
        complete_resp = self.client.post(
            reverse('doctors:update_appointment_status', args=[appt.pk]),
            {'action': 'complete'},
        )
        self.assertRedirects(complete_resp, reverse('doctors:dashboard'))
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.STATUS_COMPLETED)

    def test_doctor_cannot_book_appointment_as_patient(self):
        self.client.login(username='doctor1', password='StrongPassword#2026')
        resp = self.client.get(reverse('appointments:book_appointment', args=[self.doctor2.pk]))
        self.assertRedirects(resp, reverse('doctors:dashboard'))

    def test_unavailable_doctor_cannot_be_booked(self):
        self.doctor2.is_available = False
        self.doctor2.save(update_fields=['is_available'])
        self.client.login(username='patient1', password='StrongPassword#2026')
        resp = self.client.get(reverse('appointments:book_appointment', args=[self.doctor2.pk]))
        self.assertRedirects(resp, reverse('doctors:doctor_detail', args=[self.doctor2.pk]))

    def test_appointment_registered_in_admin(self):
        self.assertIn(Appointment, admin.site._registry)
