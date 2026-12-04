# Release FoodRush

The deployed client is https://food-rush-mu.vercel.app/ and the API readiness endpoint is https://foodrush-api-uv6e.onrender.com/healthz/. These instructions describe a future approved release. No production command is part of the test runner.

1. Review the diff and run the isolated checks in [QA_REPORT.md](QA_REPORT.md). Check the production environment examples in `backend/` and `frontend/`. Confirm the previously exposed Neon credential has been rotated and the private Render configuration uses its replacement.
2. In Render, select the repository's `backend` directory. Set `DEBUG=false`, a persistent random `SECRET_KEY` (at least 32 bytes), `ALLOWED_HOSTS=foodrush-api-uv6e.onrender.com`, and set both `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` to `https://food-rush-mu.vercel.app`. Configure the TLS Neon connection to the intended branch/database in `DATABASE_URL`. Supply the Upstash **Redis protocol TLS URL** in `REDIS_URL`. Keep secrets in the host environment. Cloudinary configuration is optional for uploads. Demo checkout needs no payment keys.
3. Use build command `pip install -r requirements.txt && python manage.py collectstatic --noinput` and start command `daphne -b 0.0.0.0 -p $PORT config.asgi:application`. Set the health check path to `/healthz/`. Daphne serves the ASGI app and WhiteNoise serves collected Django static files.
4. Before a schema change, review `python manage.py showmigrations --plan` and `python manage.py migrate --plan` in the intended environment. Take a backup and get release approval before applying `python manage.py migrate`. The QA edits introduce no migration. A controlled local shell with private production settings can do this independently of Render Shell.
5. In Vercel, select `frontend`, install with `npm ci`, build with `npm run build`, and publish `dist`. Set `VITE_API_BASE_URL=https://foodrush-api-uv6e.onrender.com/api/v1` before building. Vite embeds this public URL in the bundle. Keep the SPA rewrite in `frontend/vercel.json`.
6. Catalog setup is an independent, optional operation. First inspect existing counts and ownership. Follow [catalog import](catalog-import.md) for the dry run, owner designation, explicit import approval, admin publication, and owner opening. The local development seed is only for the marked, disposable SQLite database.
7. After release, load the homepage and a deep link such as `/restaurants/mango-tree-kitchen`. Check readiness, the public listing with the Vercel Origin header, and a detail response. Verify a returned image path on the **frontend** host. A database readiness response does not exercise Redis. To verify Redis, use an authorized test environment with two ASGI workers and observe an authenticated order event across workers.
8. If a release regresses, restore the last known working application build in the host dashboard. Review schema compatibility before rolling back application code. Treat data recovery as a separate approved operation.

## Local reproduction (PowerShell)

In an activated backend virtual environment run `python manage.py test --settings=config.demo_settings`. For Chrome tests start the Vite frontend in a separate shell with the following commands.

```powershell
cd frontend
npm ci
$env:VITE_API_BASE_URL='http://127.0.0.1:8001/api/v1'
npm run dev -- --port 5174 --strictPort
```

From the repository root run the following. Leave port 8001 free. The runner makes a temporary copy of backend source, migrates and seeds a fresh local database, starts the API, then stops that process. The temporary directory contains synthetic records only.

```powershell
$env:PLAYWRIGHT_CHANNEL='chrome'
powershell -NoProfile -File scripts/test-browser.ps1 -PythonPath backend/.venv_old/Scripts/python.exe -ApiJourneys
```
