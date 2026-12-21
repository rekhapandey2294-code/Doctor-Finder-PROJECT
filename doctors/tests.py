from decimal import Decimal

from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import Patient
from .models import Doctor


class DoctorsWorkflowTests(TestCase):
    def setUp(self):
        self.doc_user = User.objects.create_user(
            username='dr_mehta',
            email='mehta@clinic.com',
            password='StrongPassword#2026',
            first_name='Rohan',
            last_name='Mehta',
        )
        self.doctor = Doctor.objects.create(
            user=self.doc_user,
            specialization='Cardiologist',
            qualification='MBBS, MD (Cardiology)',
            experience=12,
            consultation_fee=Decimal('800.00'),
            phone='+91 9820011223',
            clinic_name='HeartCare Clinic',
            city='Mumbai',
            is_available=True,
        )

    def test_home_list_search_and_detail_pages(self):
        home = self.client.get(reverse('doctors:home'))
        self.assertEqual(home.status_code, 200)
        self.assertTemplateUsed(home, 'home.html')
        self.assertContains(home, 'Dr. Rohan Mehta')

        search = self.client.get(reverse('doctors:doctor_list'), {
            'q': 'Mehta',
            'specialization': 'Cardiologist',
            'city': 'Mumbai',
            'availability': 'available',
        })
        self.assertEqual(search.status_code, 200)
        self.assertTemplateUsed(search, 'doctors/doctor_list.html')
        self.assertContains(search, 'Dr. Rohan Mehta')

        no_match = self.client.get(reverse('doctors:doctor_list'), {'specialization': 'Dentist'})
        self.assertContains(no_match, 'No Doctors Matched Your Search')

        detail = self.client.get(reverse('doctors:doctor_detail', args=[self.doctor.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertTemplateUsed(detail, 'doctors/doctor_detail.html')
        self.assertContains(detail, 'HeartCare Clinic')

    def test_doctor_registration_and_profile_management(self):
        reg = self.client.post(reverse('accounts:doctor_register'), {
            'first_name': 'Priya',
            'last_name': 'Nair',
            'username': 'dr_nair',
            'email': 'nair@clinic.com',
            'password': 'StrongPassword#2026',
            'confirm_password': 'StrongPassword#2026',
            'specialization': 'Dermatologist',
            'qualification': 'MBBS, MD (Dermatology)',
            'experience': 8,
            'consultation_fee': '600.00',
            'phone': '+91 9811122233',
            'clinic_name': 'SkinGlow Clinic',
            'clinic_address': 'Indiranagar',
            'city': 'Bengaluru',
            'available_days': 'Mon - Fri',
            'available_time': '10:00 AM - 06:00 PM',
            'bio': 'Experienced skin specialist.',
        })
        self.assertRedirects(reg, reverse('doctors:dashboard'))

        doc = Doctor.objects.get(user__username='dr_nair')
        self.assertEqual(doc.specialization, 'Dermatologist')

        # Update own profile
        upd = self.client.post(reverse('doctors:dashboard'), {
            'first_name': 'Priya',
            'last_name': 'Nair',
            'email': 'nair@clinic.com',
            'specialization': 'Dermatologist',
            'qualification': 'MBBS, MD, DVD',
            'experience': 9,
            'consultation_fee': '750.00',
            'phone': '+91 9811122233',
            'clinic_name': 'SkinGlow Clinic',
            'clinic_address': 'Indiranagar',
            'city': 'Bengaluru',
            'available_days': 'Mon - Sat',
            'available_time': '10:00 AM - 06:00 PM',
            'bio': 'Updated bio.',
            'is_available': 'on',
        })
        self.assertRedirects(upd, reverse('doctors:dashboard'))
        doc.refresh_from_db()
        self.assertEqual(doc.experience, 9)
        self.assertEqual(doc.consultation_fee, Decimal('750.00'))

    def test_patient_cannot_access_doctor_dashboard(self):
        pat_user = User.objects.create_user(username='pat_x', email='px@example.com', password='StrongPassword#2026')
        Patient.objects.create(user=pat_user, phone='9999999999')
        self.client.login(username='pat_x', password='StrongPassword#2026')

        resp = self.client.get(reverse('doctors:dashboard'))
        self.assertRedirects(resp, reverse('accounts:dashboard'))

    def test_doctor_registered_in_admin(self):
        self.assertIn(Doctor, admin.site._registry)
