from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Patient


class AccountsWorkflowTests(TestCase):
    def test_patient_registration_login_dashboard_and_logout(self):
        # Register patient
        response = self.client.post(reverse('accounts:register'), {
            'first_name': 'Amit',
            'last_name': 'Sharma',
            'username': 'amit_patient',
            'email': 'amit@example.com',
            'password': 'StrongPassword#2026',
            'confirm_password': 'StrongPassword#2026',
            'phone': '+91 9876543210',
            'date_of_birth': '1995-04-12',
            'gender': 'Male',
            'blood_group': 'O+',
            'address': '12 MG Road, Pune',
        })
        self.assertRedirects(response, reverse('accounts:dashboard'))
        self.assertTrue(Patient.objects.filter(user__username='amit_patient').exists())

        # Dashboard renders
        dash = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertTemplateUsed(dash, 'accounts/dashboard.html')
        self.assertContains(dash, 'Amit Sharma')

        # Update own profile
        update = self.client.post(reverse('accounts:dashboard'), {
            'first_name': 'Amit',
            'last_name': 'Verma',
            'email': 'amit@example.com',
            'phone': '+91 9876543211',
            'date_of_birth': '1995-04-12',
            'gender': 'Male',
            'blood_group': 'A+',
            'address': '45 Park Street, Pune',
        })
        self.assertRedirects(update, reverse('accounts:dashboard'))
        patient = Patient.objects.get(user__username='amit_patient')
        self.assertEqual(patient.user.last_name, 'Verma')
        self.assertEqual(patient.blood_group, 'A+')

        # Logout via POST
        logout_resp = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(logout_resp, reverse('doctors:home'))

        # Login again
        login_resp = self.client.post(reverse('accounts:login'), {
            'username': 'amit_patient',
            'password': 'StrongPassword#2026',
        })
        self.assertRedirects(login_resp, reverse('accounts:dashboard'))

    def test_registration_validation_errors(self):
        User.objects.create_user(username='existing', email='existing@example.com', password='StrongPassword#2026')
        resp = self.client.post(reverse('accounts:register'), {
            'first_name': 'Test',
            'last_name': 'User',
            'username': 'EXISTING',
            'email': 'existing@example.com',
            'password': 'StrongPassword#2026',
            'confirm_password': 'DifferentPassword#2026',
            'phone': '123',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'already taken')
        self.assertContains(resp, 'already exists')
        self.assertContains(resp, 'Passwords do not match')
        self.assertContains(resp, 'valid phone number')

    def test_anonymous_dashboard_redirects_to_login(self):
        resp = self.client.get(reverse('accounts:dashboard'))
        self.assertRedirects(resp, f"{reverse('accounts:login')}?next={reverse('accounts:dashboard')}")

    def test_login_ignores_external_next_url(self):
        user = User.objects.create_user(username='pat1', email='pat1@example.com', password='StrongPassword#2026')
        Patient.objects.create(user=user, phone='9876543210')
        resp = self.client.post(reverse('accounts:login'), {
            'username': 'pat1',
            'password': 'StrongPassword#2026',
            'next': 'https://evil.example.com/phish',
        })
        self.assertRedirects(resp, reverse('accounts:dashboard'))

    def test_patient_registered_in_admin(self):
        self.assertIn(Patient, admin.site._registry)
