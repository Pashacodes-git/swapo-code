# SWAPO — Woxsen University Skill Exchange Platform

**Tagline:** *Learn. Teach. Grow. Excel.*

SWAPO is an exclusive peer-to-peer skill exchange platform built for students of **Woxsen University** using Python and Django. Every student can be both a teacher and a learner—discovering peers with complementary skills, chatting in real time, and tracking mutually confirmed learning sessions.

---

## Technology Stack

- **Backend:** Python 3, Django 6, Django ORM, Django Authentication
- **Real-Time Messaging:** Django Channels + Daphne (ASGI) with automatic HTTP polling fallback
- **Frontend:** Django Templates, HTML5, CSS3, Bootstrap 5 (responsive layout only)
- **Database:** SQLite (local development) / PostgreSQL (production via `DATABASE_URL`)
- **Static Files:** WhiteNoise

---

## Project Structure

```text
swapo-django/
├── manage.py
├── requirements.txt
├── .env.example
├── README.md
├── config/                 # Django settings, URLs, ASGI (Channels), WSGI
├── accounts/               # Custom @woxsen.edu.in User model, email verification, password reset
├── profiles/               # StudentProfile, TeachingSkill, LearningInterest, onboarding & profile editing
├── matching/               # Dashboard statistics & complementary skill matching algorithm
├── messaging/              # 1-to-1 Conversations, Messages, Channels WebSocket consumer & HTTP fallback
├── learning_sessions/      # Skill-exchange session recording & dual-confirmation tracking
├── templates/              # Server-rendered Django templates
├── static/                 # Custom CSS (swapo.css)
└── tests/                  # End-to-end automated test suite
```

---

## Local Setup & Running

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   By default, `.env.example` uses local SQLite (`db.sqlite3`), `InMemoryChannelLayer`, and Django's `console.EmailBackend` (so email verification codes and links print directly to your terminal).

4. **Run database migrations:**
   ```bash
   python manage.py migrate
   ```

5. **Start the development server:**
   ```bash
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/` in your browser.

---

## Running Automated Tests

```bash
python manage.py test
```

---

## Production Deployment Notes

1. Set `DEBUG=False` and configure a strong `SECRET_KEY` and `ALLOWED_HOSTS` in `.env`.
2. Uncomment `psycopg[binary]` and `channels-redis` in `requirements.txt` and install them.
3. Set `DATABASE_URL` to your PostgreSQL connection string and `REDIS_URL` to your Redis instance.
4. Configure SMTP settings (`EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`) for live `@woxsen.edu.in` verification emails.
5. Collect static files and run migrations:
   ```bash
   python manage.py collectstatic --noinput
   python manage.py migrate
   ```
6. Serve the ASGI application with Daphne (or Uvicorn):
   ```bash
   daphne -b 0.0.0.0 -p 8000 config.asgi:application
   ```

### WebSocket Fallback Limitation
If deploying to a WSGI-only host that does not support WebSockets, SWAPO automatically falls back to standard Django HTTP POST submission and lightweight 4-second JSON polling (`/messages/<id>/poll/`), ensuring messaging remains functional without WebSockets.

---

*Developed by Nasir SattarPasha Momin, 26WU0102161*
