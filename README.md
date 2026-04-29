# AI Business Plan Generator (MVP)

Clean SaaS MVP built with:
- Django (templates)
- PostgreSQL (production-ready config, SQLite fallback for dev)
- Celery + Redis (background generation)
- WeasyPrint (HTML -> PDF)
- Django auth (email/password)

## Quick start (dev, SQLite)

```powershell
cd C:\Users\Azizbek\ai-business-plan-generator
venv\Scripts\python -m pip install -r requirements.txt

venv\Scripts\python manage.py migrate
venv\Scripts\python manage.py runserver
```

Registration -> Create New Plan -> open Status -> Result -> Download PDF.

## Background generation (recommended)

1. Start Redis:
```powershell
docker run -p 6379:6379 redis:7
```

2. Start Celery worker:
```powershell
venv\Scripts\celery -A config worker -l info
```

For full scheduling support, you can also run Celery beat:
```powershell
venv\Scripts\celery -A config beat -l info
```

### Celery “always eager” in dev

By default in this MVP, `CELERY_TASK_ALWAYS_EAGER=True` when `DEBUG=True`, so generation runs immediately even without a worker.
Disable it in production by setting `DEBUG=False` and starting the worker.

## Environment variables

Create `.env` in the project root (optional):

```env
SECRET_KEY=change-me
DEBUG=true
ALLOWED_HOSTS=localhost,127.0.0.1

CELERY_BROKER_URL=redis://127.0.0.1:6379/0
CELERY_RESULT_BACKEND=django-db

POSTGRES_DB=ai_business
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
```

## Data model notes

Business plan text is stored by sections (`BusinessPlan`) and financial metrics are stored separately (`FinancialModel`).
Each generation is a new `PlanVersion` with its own PDF (`GeneratedFile`) and generation log entries (`GenerationLog`).

