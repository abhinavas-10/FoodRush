# FoodRush deployment readiness

Status: configuration preparation only. No services were created or deployed. Backend checks are blocked in the current Windows workspace because Python is not available and the existing `.venv` references a Python 3.14 executable that the sandbox denies access to.

## Prepared configuration

- `backend/.env.production.example` documents secret-free production variable names and safe placeholders.
- Django refuses `DEBUG=false` unless an explicit host list, PostgreSQL `DATABASE_URL`, and CORS origin are configured. Channels requires Redis outside DEBUG.
- HTTPS redirect/proxy handling, secure session/CSRF cookies, HSTS, nosniff, referrer policy, and frame denial are configured for production mode.
- WhiteNoise serves collected Django static files, including Django admin assets. `STATIC_ROOT` is `backend/staticfiles/` and is ignored by Git.
- `frontend/.env.production.example` documents the Vite build-time API URL.
- `frontend/vercel.json` provides SPA fallback routing for React Router paths.
- `GET /healthz/` reports `200 {"status":"ok"}` when the API can query its database and `503 {"status":"unavailable"}` otherwise. It returns no configuration or record data.

## Host settings checklist

### Vercel frontend

1. Set the project root to `frontend` and use the Vite preset.
2. Set `VITE_API_BASE_URL` to `https://<api-host>/api/v1` before building.
3. Add the exact Vercel production domain to backend `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`.
4. Vercel Hobby is free for personal, non-commercial projects; observe its included usage and account restrictions. [Vercel Hobby](https://vercel.com/docs/plans/hobby)

### Render Django/ASGI backend

- Root directory: `backend`
- Build: `pip install -r requirements.txt && python manage.py collectstatic --noinput`
- Start: `daphne -b 0.0.0.0 -p $PORT config.asgi:application`
- Health check: `/healthz/`
- Set `DEBUG=false`, a newly generated `SECRET_KEY`, exact `ALLOWED_HOSTS`, PostgreSQL `DATABASE_URL`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, Redis `REDIS_URL`, and Cloudinary values in the host's private environment settings.
- Run `python manage.py migrate` as an explicit release step only after reviewing the migration plan and taking a database backup. Do not run migrations in the frontend build or against the existing local SQLite database.
- Keep `RAZORPAY_KEY_ID` test-prefixed (`rzp_test_`) and configure only test-mode secrets. Never enable live keys.
- Render Free web services spin down after inactivity and can take about a minute to wake. Free Render Postgres expires after 30 days and has no backups; Free Key Value is in-memory and loses data on restart. These tiers are suitable for demos, not production reliability. [Render free limits](https://render.com/docs/free)

### Neon PostgreSQL

- Use a PostgreSQL connection string with TLS, for example `postgresql://...?...sslmode=require`; keep it private.
- Back up before migration and monitor compute/storage. Neon’s current Free plan documentation describes 100 CU-hours and 1 GB storage per project; paid usage can incur charges. [Neon free-plan update](https://neon.com/blog/neon-free-plan-1-gb-per-project)

### Cloudinary and Redis

- Cloudinary upload credentials belong only in backend environment variables. Current Free service includes 25 monthly credits shared across transformations, storage, and image bandwidth; monitor use and review pricing before exceeding the quota. [Cloudinary pricing](https://cloudinary.com/pricing)
- Configure a TLS Redis URL (`rediss://`) from a compatible hosted service. Channels uses Redis for transient groups/events, not durable message history. WebSocket clients reconnect and order details poll as a fallback, but a sleeping/restarting free Redis/web service can interrupt live updates.

## Windows local verification

From CMD, install/select a supported Python 3.11–3.13 runtime first. The checked-in virtual environment currently points at an inaccessible Python 3.14 location; recreate only the virtual environment, never the database:

```cmd
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush\backend
rmdir /s /q .venv
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
copy .env.example .env
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
python manage.py test
```

`rmdir` above removes only the broken Python environment; do not remove `db.sqlite3`. For local PostgreSQL/Redis, set a local-only `POSTGRES_PASSWORD` and use `docker compose up -d postgres redis`, then point `DATABASE_URL` and `REDIS_URL` at those local services before running tests. Apply migrations only to a development database after reviewing `migrate --plan`.

Frontend from a separate CMD window:

```cmd
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush\frontend
npm.cmd ci
npm.cmd run check
npm.cmd run build
```

## Not verified yet

- Django system checks, migration drift/application, backend tests, and database-specific behavior.
- PostgreSQL/Redis integration, Django admin static delivery, browser routes after Vercel rewrites, CORS/CSRF on deployed domains, and WebSocket proxy behavior.
- Payment callback/webhook behavior against Razorpay Test Mode. Never use live credentials for these checks.
- Lighthouse or viewport screenshot review. Browser automation was unavailable in this session.
