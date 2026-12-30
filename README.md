# Doctor Finder

[![Django](https://img.shields.io/badge/Django-6.1.3-green.svg)](https://www.djangoproject.com/)
[![Gunicorn](https://img.shields.io/badge/Server-Gunicorn-499848.svg)](https://gunicorn.org/)
[![Live Demo](https://img.shields.io/badge/Live_Demo-Render-46E3B7.svg)](https://doctor-finder-project-2.onrender.com)

A Django web application for discovering doctors, registering patient and doctor accounts, and booking or managing appointments.

🌐 **Live Demo:** [https://doctor-finder-project-2.onrender.com](https://doctor-finder-project-2.onrender.com)

---

## Features

- **Doctors (`doctors` app)**: Browse doctors, view doctor details, manage doctor dashboard, and update appointment statuses.
- **Accounts (`accounts` app)**: Patient registration, doctor registration, login/logout, and patient dashboard.
- **Appointments (`appointments` app)**: Book appointments with a doctor, view booked appointments, and cancel appointments.
- **Admin**: Django Admin Portal at `/admin/`.

## Tech Stack

- **Backend**: Django 6.1.3, SQLite (default local DB)
- **Production**: Gunicorn 26.2.0, WhiteNoise 6.12.0 (static files)
- **Hosting**: Render (`render.yaml`, `build.sh`, `Procfile`)

## Local Setup

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000` in your browser.

## Deployment (Render)

- **Build Command**: `bash build.sh`
- **Start Command**: `python manage.py migrate --no-input && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
- **Environment Variables**: `SECRET_KEY`, `DEBUG=False`
