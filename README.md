# FoodRush

FoodRush is an original, mobile-first food delivery application. This repository currently covers **Phase 1**: Django and JWT foundations, restaurant/menu models and public read APIs, local sample data, and a React restaurant browsing interface. The full architecture, schema, API design, folders, and phased plan are in [docs/architecture.md](docs/architecture.md).

## Stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Lucide icons, responsive local UI components.
- **Backend:** Python, Django, Django REST Framework, Simple JWT, CORS headers.
- **Database:** SQLite for zero-setup local development; PostgreSQL via `DATABASE_URL`.
- **Phase 1 apps:** `accounts`, `restaurants`, and `menu`. Planned apps: `cart`, `orders`, `delivery`, and `reviews`.

## Local setup

### Backend

```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py makemigrations accounts restaurants menu
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

### Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The web app uses a local sample preview if the API cannot be reached. Configure the API URL in `frontend/.env`. Tailwind is set up; the current screens use local UI primitives, with shadcn/ui component adoption left for the next UI pass.

## Environment variables

`backend/.env.example` contains the API configuration:

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Django signing key; use a local development value only here. |
| `DEBUG` | Enables development mode (`true` locally). |
| `ALLOWED_HOSTS` | Comma-separated Django host names. |
| `DATABASE_URL` | Database connection; defaults to local SQLite. |
| `CORS_ALLOWED_ORIGINS` | Comma-separated allowed frontend origins. |

`frontend/.env.example` defines `VITE_API_BASE_URL` (defaults in code to `http://localhost:8000/api/v1`). Keep real `.env` files and credentials out of Git; the ignore rules exclude them while allowing `.env.example` files.

## Phase 1 API

Base URL: `http://localhost:8000/api/v1/`.

| Method | Endpoint | Access / behavior |
| --- | --- | --- |
| `POST` | `/auth/token/` | Obtain JWT access and refresh tokens. |
| `POST` | `/auth/token/refresh/` | Refresh an access token. |
| `GET` | `/auth/me/` | Authenticated current user and role. |
| `GET` | `/restaurants/` | Public paginated published restaurants; accepts `search` and `cuisine`. |
| `GET` | `/restaurants/{slug}/` | Public restaurant detail with available menu items. |
| `GET` | `/restaurants/{slug}/menu/` | Public available menu items for a published restaurant. |

JWT is configured as the DRF authentication foundation. Cart, checkout, ordering, role-scoped mutations, and real-time updates are not Phase 1 endpoints.

## Checks

After installing the dependencies, run backend tests with `python manage.py test` and frontend production type/build validation with `npm run build`.

## Development roadmap

1. **Foundation (current):** Django/JWT setup, restaurant/menu models, read-only discovery API, repeatable demo data, and browsing UI.
2. **Customer ordering:** customization, cart, checkout validation, orders, and history.
3. **Operations:** restaurant-owner tools, delivery partner workflow, and role-based permissions.
4. **Live updates and test payments:** Django Channels order events and Razorpay test mode behind a payment abstraction.
5. **Production hardening:** PostgreSQL, Cloudinary responsive images, observability, accessibility, and security review.

No live payments, production credentials, paid services, or production changes are part of this repository setup. Demo food images are remote Unsplash URLs; Cloudinary remains a later milestone.
