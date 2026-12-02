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

## Current Phase 4 architecture

Phase 1–3 tables and APIs are reused. These additive fields/models extend existing records; the implementation does not introduce a second order, cart, or delivery-assignment workflow:

- `Restaurant.latitude/longitude` are optional public business coordinates. `Order.delivery_latitude/longitude` are private delivery pins and `estimated_delivery_at` is a server-maintained estimate.
- `DeliveryPartnerProfile.latitude/longitude`, `is_location_sharing`, and `location_is_simulated` hold current consenting location. Coordinates appear only in a customer-authorized order detail/event and are cleared at delivery or when sharing stops.
- `DeliveryAssignmentHistory` records assignment, acceptance, decline and reassignment events; existing `DeliveryAssignment` remains authoritative. Assignment selection locks eligible partner profiles, excludes busy partners, and uses restaurant proximity where coordinates are set.
- `PaymentTransaction` records attempts, provider IDs, server-calculated amount in minor units, status and failure reason. `PaymentWebhookEvent` deduplicates signed provider events. `Order.payment_status` remains independent of delivery lifecycle status.
- `Notification` and `NotificationPreference` persist user-owned notifications, unread state and in-app preference flags. Unique event keys prevent duplicate notification creation.

### Order and payment event path

DRF mutations validate ownership and legal state changes in database transactions. They register `transaction.on_commit` callbacks; after commit the publisher sends compact data to `order_{id}` and creates user-scoped notifications. A WebSocket authenticates with an access JWT in its first frame. Every `subscribe.order` checks customer, restaurant owner, assigned partner, or admin access before joining the group. Notification groups are derived from the authenticated user ID.

HTTP remains authoritative. The client refreshes order details after events and polls every 12 seconds while disconnected. Channels uses Redis through `channels_redis` when `REDIS_URL` is configured; a single-process in-memory layer is permitted only in DEBUG.

Online payment initiation locks the customer-owned order and derives amount from `Order.total`. Pending attempts are reused; failed attempts can be retried. A checkout callback cannot mark payment as paid without server-side HMAC verification. Webhooks are checked against the raw request body and have unique event IDs. Only a `rzp_test_` key ID is accepted. With no keys, the DEBUG-only server-side simulation uses the same reconciliation path and is disabled outside DEBUG.

### Phase 4 endpoints

| Path | Purpose |
| --- | --- |
| `POST /api/v1/orders/{id}/payment/` | Initiate/reuse a payment attempt. |
| `POST /api/v1/payments/verify/` | Verify signed Razorpay Checkout response. |
| `POST /api/v1/payments/webhook/` | Validate and idempotently reconcile webhook events. |
| `POST /api/v1/payments/{id}/simulate/` | DEBUG-only simulated success/failure. |
| `POST /api/v1/payments/{id}/failed/`, `GET /api/v1/payments/`, `GET /api/v1/payments/{id}/` | Record a non-successful checkout and access own payment history/receipt. |
| `GET/PATCH /api/v1/notifications/`, `PATCH /api/v1/notifications/{id}/` | User-owned notification history and read state. |
| `GET/PATCH /api/v1/notification-preferences/` | User-owned in-app preferences. |
| `PATCH /api/v1/partner/location/` | Consent-backed location update or clear sharing. |
| `POST /api/v1/partner/assignments/{id}/simulate-location/` | DEBUG-only sample route interpolation. |
| `POST /api/v1/orders/{id}/reorder/` | Transactionally rebuild cart from available menu items/options. |
| `ws://host/ws/orders/` | JWT-authenticated order and notification subscriptions. |

`docker-compose.yml` provides local PostgreSQL 16 and Redis 7 with named volumes. Supply `POSTGRES_PASSWORD` in the shell, and configure `DATABASE_URL`/`REDIS_URL` in the backend environment. Leaflet uses OpenStreetMap tiles with attribution; its dashed straight route is illustrative and no paid routing provider is called.

The repository still requires generated and reviewed Django migrations. Runtime checks were blocked in the implementation workspace because Django and frontend packages were unavailable and registry access was restricted; source compilation does not verify schema or API behavior. See README for Windows setup and manual checks.
## Phase 5 service boundaries

- `apps.personalization` owns preferences, favorites, viewed-item history and saved addresses. Ranking code is in `services.py`; it reads delivered `OrderLine` rows and current available menu entries. TF-IDF/cosine are optional capability backed by scikit-learn; deterministic fallback preserves cold-start behavior.
- `apps.discovery` records normalized search activity and serves full-text/fuzzy results, suggestions and aggregate trends. PostgreSQL search ranking uses Django `SearchVector`/`SearchRank`; SQLite avoids postgres-only APIs. RapidFuzz is optional with case-insensitive fallback. Customer recent queries filter by authenticated user.
- `apps.coupons` owns promotion definitions and redemptions. Checkout locks the coupon and stock rows inside the existing order transaction, recomputes price from current menu, applies discount, reserves redemption, decrements inventory and creates the order. Coupon preview never reserves quota.
- `apps.reviews` keeps its one-review-per-order verified-purchase rule. `menu_item` is only accepted when it appears in the delivered order. Owner replies are scoped by restaurant owner; reporting and moderation are separate operations.
- Owner analytics aggregate only owned restaurants. Admin gross sales and commission derive from eligible delivered orders. Search trends and recommendations are based on recorded queries and delivered order lines, not manually curated dashboard values.

Phase 5 endpoints are listed in README. No customer location is used for discovery yet; a platform-wide trending list must not be presented as a geographically measured result. No dedicated PostgreSQL GIN expression index or recommendation cache has been introduced, so large-scale query performance remains unmeasured. Model changes need reviewed additive migrations before a database can be upgraded.
