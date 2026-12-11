# Online Banking System

An educational Django banking simulator demonstrating authenticated account management, transactional balance updates and scheduled interest processing.

> Simulation only. Do not use real funds or personal customer data.

## Features
- Email-based registration and authentication
- Savings and current account types
- Deposits and withdrawals with balance and amount validation
- Account-scoped transaction history and date filtering
- Scheduled interest using Celery and Redis
- Atomic database updates and environment-based configuration
- Optional PostgreSQL database

## Architecture

Browser → Django views/forms → Django ORM → SQLite or PostgreSQL

Celery Beat → Redis → Celery worker → interest transactions

## Local development

Use Python 3.12 and Git. Redis is required for scheduled tasks.

```bash
git clone https://github.com/KRISHBHADWAL/python_project.git
cd python_project/banking-system
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=1
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` and set environment variables using `$env:DJANGO_DEBUG="1"` and `$env:DJANGO_SECRET_KEY="your-generated-secret"`.

Open http://127.0.0.1:8000. Create account types in the Django admin before registering users.

## Background processing

Start Redis and run these in separate terminals with the same environment:

```bash
celery -A banking_system worker -l info
celery -A banking_system beat -l info
```

## Configuration

| Variable | Purpose |
| --- | --- |
| DJANGO_SECRET_KEY | Required random secret |
| DJANGO_DEBUG | Set to 1 for local development only |
| DJANGO_ALLOWED_HOSTS | Comma-separated hosts |
| POSTGRES_DB | Enables PostgreSQL when set |
| POSTGRES_USER / POSTGRES_PASSWORD | Database credentials |
| POSTGRES_HOST / POSTGRES_PORT | Database endpoint |
| CELERY_BROKER_URL | Redis broker |
| CELERY_RESULT_BACKEND | Redis result backend |

SQLite is intended for local demonstrations; PostgreSQL is recommended for concurrent transaction testing.

## Verification

```bash
python manage.py check
python manage.py test
```

The dependency upgrade requires regression testing before deployment. See SECURITY.md in the application directory for limitations. Rotate any previously committed secrets.

## Roadmap

- Account-to-account transfers and double-entry ledger
- Idempotency and reconciliation
- Downloadable statements and dashboard analytics
- Multi-factor authentication and expanded concurrency tests

## Attribution

Based on the original [banking-system](https://github.com/saadmk11/banking-system) project. Retain upstream notices and applicable licensing.
