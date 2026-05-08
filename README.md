M06T08 — News Application

Setup (development)
1. Create virtual env and install requirements
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt

2. Run migrations and create superuser
   python manage.py makemigrations
   python manage.py migrate
   python manage.py createsuperuser

3. Run the server
   python manage.py runserver

Notes
- Tests: python manage.py test
- External posting to X/Twitter and email notifications can be disabled via env flags in `settings.py`.

Files of interest:
- `accounts.models.CustomUser` — custom user with role and subscriptions
- `news.models` — Publisher, Article, Newsletter models
- `news.signals` — approval signal handlers to send emails and post to X
- `news.api` — serializers and API views
- `news.tests` — unit tests for models, signals, and API

This scaffold only provides illustrative implementations and unit tests; update or integrate with your project settings before running in production.