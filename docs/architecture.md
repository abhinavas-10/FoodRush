# FoodRush Architecture and Phase Plan

## Product architecture

FoodRush is a mobile-first food marketplace with a React + TypeScript + Vite client and a Django REST Framework API. PostgreSQL is the production database. JWT access/refresh tokens protect customer, restaurant-owner, delivery-partner, and admin workflows. Public restaurant discovery and menu browsing are read-only; mutations are role- and ownership-scoped.

### Planned Django apps
- `accounts`: custom user, role, profile, JWT authentication, account permissions.
- `restaurants`: restaurant identity, address, hours, cuisine tags, publication status, owner membership.
- `menu`: categories, menu items, dietary/allergen metadata, option groups and options.
- `cart`: user cart, item quantities, selected customizations, pricing snapshots.
- `orders`: checkout snapshot, lifecycle/status, order history, cancellation rules.
- `delivery`: partner profile, assignment, delivery state and location events.
- `reviews`: completed-order reviews, ratings, moderation.

### Data model (planned)
`User(id, email, password_hash, role, is_active, created_at)`; `CustomerProfile(user_id, phone, default_address)`; `Restaurant(id, owner_id, name, slug, description, address, latitude, longitude, cuisine, image_url, rating, delivery_minutes, delivery_fee, is_published, created_at)`; `MenuCategory(id, restaurant_id, name, sort_order)`; `MenuItem(id, category_id, name, description, price, image_url, is_vegetarian, is_available)`; `OptionGroup(id, menu_item_id, name, required, min_select, max_select)`; `Option(id, group_id, name, price_delta)`; `Cart(id, user_id, restaurant_id, updated_at)`; `CartLine(id, cart_id, menu_item_id, quantity, unit_price_snapshot, selections_json)`; `Order(id, customer_id, restaurant_id, delivery_partner_id, status, subtotal, delivery_fee, tax, total, address_snapshot, created_at)`; `OrderLine(id, order_id, item_name_snapshot, quantity, unit_price, selections_json)`; `Review(id, order_id, customer_id, restaurant_id, rating, body, created_at)`. Use Decimal money fields, indexed foreign keys, unique email/slug and one review per order. Later migrations add delivery and payment records.

## API design
Base path `/api/v1/`. JWT endpoints: `POST /auth/token/`, `POST /auth/token/refresh/`, `GET /auth/me/`. Public read-only discovery: `GET /restaurants/?search=&cuisine=&ordering=`, `GET /restaurants/{slug}/`, `GET /restaurants/{slug}/menu/`. Later authenticated endpoints: `/cart/` (GET/PUT/DELETE), `/orders/` (POST/GET), `/orders/{id}/`, `/owner/restaurants/`, `/partner/deliveries/`, `/reviews/`. DRF serializers validate input; permissions enforce role, ownership, and order participation. Pagination and consistent field errors are standard. Phase 1 implements auth foundation plus the public restaurant/menu reads only.

## Folder structure

```text
backend/
  config/                 settings, urls, WSGI/ASGI
  apps/accounts/          user and JWT foundation
  apps/restaurants/       restaurant model and public API
  apps/menu/              category/item models and public API
  apps/{cart,orders,delivery,reviews}/  later milestones
  manage.py requirements.txt .env.example
frontend/
  src/{components,lib,pages,types}/ React + TS app
  package.json vite.config.ts tailwind.config.ts
  .env.example
  index.html
  ...
docs/architecture.md
```

## Phased implementation
1. **Foundation (this delivery):** repo setup, Django settings/custom user/JWT, restaurant and menu models, public read APIs, deterministic demo-data command, React browsing UI, env examples, basic backend/frontend checks.
2. **Customer ordering:** cart and customization, address and checkout validation, order creation/history, role-aware account flows.
3. **Operations:** restaurant-owner menu/order tools, delivery-partner assignments/status, admin moderation and permissions.
4. **Live updates and payment:** Django Channels/WebSockets for order events; Razorpay test mode behind a payment abstraction, webhook verification and idempotency. No real charges or live credentials in earlier phases.
5. **Hardening and release:** PostgreSQL deployment, Cloudinary upload/configuration, observability, accessibility/performance review, security and end-to-end coverage.

## Phase 1 decisions
SQLite is the zero-setup local default; configure PostgreSQL through `DATABASE_URL` when available. Images are remote URLs in demo data; Cloudinary is a future configurable media backend and no paid service is required. The UI uses original FoodRush styling and works without authentication for public browsing. JWT settings and role fields establish the foundation, without pretending future workflows are implemented.
