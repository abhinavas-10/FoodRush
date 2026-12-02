# FoodRush

FoodRush is an original mobile-first restaurant discovery and food delivery demo with customer ordering, role-based operations, private order updates, consent-based location sharing and notifications.

**Online payment integration is postponed. FoodRush supports demo-only order placement without collecting real payments.** Checkout shows **Place Demo Order** and **Online Payment — Coming Soon**. The legacy `cash_on_delivery` API value preserves the existing order state machine; it does not indicate real cash collection in this demo. All payment mutation endpoints are disabled by `ONLINE_PAYMENTS_ENABLED = False`; no environment key enables them. Historical payment records remain readable. See [current frontend QA and continuation checklist](docs/qa/frontend-completion.md).

## Stack and architecture

- **Web:** React, TypeScript, Vite, Tailwind CSS, React Router, Leaflet, React Leaflet, Lucide. The UI uses the project’s local accessible components and FoodRush styles.
- **API:** Python, Django, Django REST Framework, Simple JWT, Django Channels and Daphne.
- **Data and events:** PostgreSQL or SQLite, Redis-backed Channels in multi-process use, in-memory Channels for local DEBUG without Redis.
- **Django apps:** `accounts`, `restaurants`, `menu`, `cart`, `orders`, `delivery`, `reviews`, `notifications`, `payments`.
- **Images/maps:** optional Cloudinary uploads and responsive Cloudinary transforms; OpenStreetMap tiles with attribution. The drawn route is illustrative, not turn-by-turn routing.

The current order, restaurant, cart, and delivery models remain the source of truth. Order events are published after database commit, and REST remains the fallback/source for refreshed order details. See [the system architecture](docs/architecture.md), [Phase 3 plan](docs/phase3-plan.md), and [Phase 4 plan](docs/phase4-plan.md).

## Features by role

- **Customer:** discover restaurants, customize food, persistent cart, demo-only order placement without payment, order history/detail, reorder, cancellation eligibility, review, live timeline, ETA, order-specific map and notifications.
- **Restaurant owner:** edit business details and coordinates, hours/open state, categories/menu/prices/availability, validated image upload, order lifecycle actions, sales, best sellers and reviews.
- **Delivery partner:** profile/availability, delivery acceptance/reassignment, pickup/drop-off workflow, earnings, and browser-consented location sharing during active deliveries. DEBUG includes an explicitly labelled route simulation.
- **Admin:** database-backed analytics, user/restaurant/order/category management, partner approval, assignment overrides, commission reporting, and admin activity.

Object access is scoped to the current customer, restaurant owner, assigned delivery partner, or platform admin. Public registration always creates a customer.

## Windows local setup

The repository includes Django migrations. Review pending migrations before applying them to any existing database. For a local demo, use the isolated database below.

### PostgreSQL and Redis (optional, recommended for Channels)

Install Docker Desktop, then in **Windows CMD**:

```cmd
set POSTGRES_PASSWORD=foodrush-local-development
docker compose up -d postgres redis
```

For PostgreSQL, set `DATABASE_URL=postgres://foodrush:foodrush-local-development@localhost:5432/foodrush` in `backend/.env`. Set `REDIS_URL=redis://localhost:6379/0`. Docker volumes preserve local database and Redis data. SQLite plus the in-memory channel layer work for a single local development process without Docker.

### Backend (Windows CMD)

```cmd
cd backend
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

Run the following in the activated backend terminal. On first setup, confirm `backend\foodrush-demo.sqlite3` is absent before migrating. If that filename already belongs to another database, stop and keep that file.

```cmd
set DJANGO_SETTINGS_MODULE=config.demo_settings
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
set FOODRUSH_DEMO_PASSWORD=choose-a-unique-local-password
python manage.py seed_demo --confirm-disposable
python manage.py test
python manage.py runserver 127.0.0.1:8001
```

The demo settings select the dedicated SQLite database and in-memory Channels even if `backend/.env` specifies a database or Redis server. These settings blank Razorpay and Cloudinary credentials for the demo process and disable online payment actions. Set a generated `SECRET_KEY` in `backend/.env` if you want logins to survive server restarts. Keep the demo API bound to loopback.

The seed command accepts only the dedicated local SQLite path with DEBUG enabled. It marks a freshly migrated database after checking for application rows, adds missing demo records on later runs, and leaves existing records unchanged. It creates ten fictional kitchens with 120 dishes, sample verified-purchase reviews, and four role accounts.

### Frontend (second CMD window)

```cmd
cd frontend
npm install
npm run check
npm run build
set VITE_API_BASE_URL=http://localhost:8001/api/v1
npm run dev -- --port 5174 --strictPort --bypass-lock
```

Open `http://localhost:5174` for the isolated demo. The Vite command above can run alongside an existing local FoodRush dev server.

### Development-only sample users

The guarded `seed_demo` command creates these accounts with the local `FOODRUSH_DEMO_PASSWORD` value. If it is unset, the command generates and prints a random password only for newly created accounts. Keep that password private; existing matching accounts keep their current password.

| Role | Email |
| --- | --- |
| Customer | `customer@foodrush.test` |
| Restaurant owner | `owner@foodrush.test` |
| Delivery partner | `partner@foodrush.test` |
| Admin | `admin@foodrush.test` |

Existing matching accounts are left unchanged; their password is not reset or printed.

### Manual demo checklist

- At **1600 × 900** and **390 × 844**, check the homepage table, photo crops, cuisine strips, kitchen picker, discovery cards, and mobile navigation for missing images, overlapping text, and horizontal overflow. Drag or swipe the table, open a menu chapter with the previous/next buttons, and repeat with reduced motion enabled. Inspect keyboard focus, the cart summary, and checkout controls.
- Register a separate customer. Login, search for Paneer tikka, filter by Kerala, save a favorite, and add the Large Paneer tikka from Mango Tree Kitchen. Confirm the server subtotal changes when you change quantity. Place a demo order without payment and open its timeline.
- As the owner, open Mango Tree Kitchen, add a menu item and move the new order through Accept, Prepare and Ready. As the online partner, accept the assignment and mark Pickup, Out for delivery and Delivered. Refresh the customer timeline and compare against the admin order and analytics views.
- Run `python manage.py test apps.payments --settings=config.demo_settings` for postponed-payment guards and isolated future-integration regression tests. Do not configure payment credentials.
- Check loading with network throttling. Temporarily stop the disposable API and confirm discovery offers Retry and the editorial carousel never adds preview dishes to the cart. Reconnect before checkout.

Demo catalog images are original generated illustrative food assets stored locally. See `docs/image-audit/README.md` for provenance and verification. All restaurants and reviews are fictional.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` | Django security and local mode. A real secret is required outside DEBUG. |
| `DATABASE_URL` | SQLite default or local PostgreSQL connection. |
| `REDIS_URL` | Redis channel layer; required when `DEBUG=false`. |
| `CORS_ALLOWED_ORIGINS` | Trusted browser origins for HTTP and WebSocket requests. |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | **Razorpay Test Mode only** (`rzp_test_…` key ID). Keep in `backend/.env`; never add to React or Git. |
| `RAZORPAY_WEBHOOK_SECRET` | Test webhook HMAC secret, stored only in backend environment. |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Optional image upload service; leave blank to disable uploads. |
| `VITE_API_BASE_URL` | Frontend API base URL. WebSocket URL is derived from its origin. |
| `POSTGRES_PASSWORD` | Local Docker Compose database password; provide in the shell, not in source control. |

Payment credentials are not needed. Leave all Razorpay variables blank. The future integration is isolated behind the disabled feature setting; only isolated automated tests opt in through Django settings overrides. No checkout SDK is loaded by React. All payment POST endpoints listed below return a Coming Soon denial while postponed; GET history endpoints remain available.

## API endpoints

Base HTTP path: `/api/v1/`. JWT access tokens expire after 30 minutes; refresh tokens rotate. Key Phase 4 paths:

| Method/path | Access and purpose |
| --- | --- |
| `GET /orders/{id}/` | Customer-owned order, status history, ETA, payment summary and private locations. |
| `POST /orders/{id}/reorder/` | Rebuild the current customer’s cart from still-available order items/options in a transaction. |
| `POST /orders/{id}/payment/` | Create/reuse an idempotent pending Razorpay test or DEBUG simulation attempt using the server-calculated total. |
| `POST /payments/verify/` | Verify the Razorpay checkout HMAC signature for the authenticated customer’s order. |
| `POST /payments/webhook/` | Verify `X-Razorpay-Signature`, deduplicate event ID, reconcile capture/failure/refund events. |
| `POST /payments/{id}/simulate/` | DEBUG-only authenticated server-side success/failure simulation. |
| `POST /payments/{id}/failed/`, `GET /payments/`, `GET /payments/{id}/` | Record a non-successful checkout report and view the current customer’s payment history/receipt. |
| `GET /notifications/`, `PATCH /notifications/`, `PATCH /notifications/{id}/` | Current user’s paginated history, mark all read, or mark a notification read. |
| `GET/PATCH /notification-preferences/` | Current user’s in-app notification settings. |
| `PATCH /partner/location/` | Approved partner location update after explicit consent; `{share:false}` stops and clears it. |
| `POST /partner/assignments/{id}/simulate-location/` | DEBUG-only simulated point along the explicitly labelled sample route. |

Existing Phase 1–3 auth, restaurant/menu, cart, owner, partner, admin, order-transition, and review endpoints are documented in `docs/architecture.md` and remain available.

## WebSocket events

Connect to `/ws/orders/`. Send `{"type":"authenticate","token":"<access JWT>"}` as the first client frame, then `{"type":"subscribe.order","order_id":123}`. The consumer checks ownership/participation before joining that order’s group. Send `{"type":"subscribe.notifications"}` for the authenticated user’s private notification stream. Server messages include `connection.authenticated`, `subscription.confirmed`, `order.update`, and `notification.new`. Clients reconnect with backoff and poll order detail every 12 seconds while disconnected. Channels events are published after a successful database commit.

## Payment, map, and notification notes

- Payment methods are COD and Razorpay Test Mode. No real charges or refunds occur. A duplicate verified test capture triggers a test-mode refund request; signed refund webhooks reconcile it to `refunded`. A failed refund request is flagged for support review; there is no manual refund console.
- Partner location is never requested without an explicit user action. Browser GPS updates are accepted only during that partner’s active delivery and are visible to that order’s customer. Delivery is cleared after completion or when the partner stops sharing.
- Map tiles are served from OpenStreetMap’s standard tile endpoint with attribution. The client displays a straight-line illustrative route because road routing is not configured.
- Notifications are persistent, user-scoped records with unread counts and preference controls, delivered live through the authenticated private channel group.

## Verification and readiness

Frontend and backend runtime checks must be run against local development services before release. The deployment configuration checklist and Windows commands are in [docs/deployment-readiness.md](docs/deployment-readiness.md).

## Roadmap

1. Foundation: browse restaurants and menus.
2. Customer ordering: JWT, cart/customization, transactional COD checkout and order history.
3. Operations: owner, delivery partner and admin dashboards with order workflow.
4. Live delivery: authenticated Channels, notifications, location map, test-only payment integration and retries.
5. Hardening: reviewed migrations, PostgreSQL/Redis integration tests, accessibility and load testing, observability, real route/ETA integration, and production review.

## Phase 5: discovery and personalization

Phase 5 adds `personalization`, `discovery`, and `coupons` Django apps and extends existing menu, order, review, and dashboard models. It reuses the current cart and order sources of truth; it does not add parallel transaction models.

### Recommendations

`apps.personalization.services.recommend_items` ranks available menu items using delivered-order popularity, a customer's completed-order cuisine history, explicit favorite cuisines, vegetarian preference, price range, and recent viewed items. Scikit-learn TF-IDF plus cosine similarity uses names, descriptions, categories, cuisine, and restaurant-provided tags for content similarity. Cold-start uses currently available menu items with observed popularity and stable ID tie-breaking. These are transparent ranking heuristics, not a trained predictive model; no accuracy, uplift, or evaluation score is claimed. Similar-dish results reuse content similarity. Trending and popular restaurants use delivered order records. No customer location signal is available for meaningful distance ranking, so “trending near you” is currently platform-wide. Dietary tags are supplied by restaurants; no nutrition facts are inferred.

### Search

`GET /api/v1/search/?q=...` recognizes price ceilings, vegetarian/vegan/high-protein terms, and matching cuisine names. PostgreSQL uses Django full-text rank; SQLite uses portable case-insensitive filtering. RapidFuzz expands candidates for typo-tolerant ranking. Browser requests are debounced and aborted when superseded. Search activity powers observed suggestions/trends, and authenticated recent history is private to the customer. Search is throttled to 60 requests/minute.

### Reviews

One review is permitted per delivered order. Only that order's customer may submit it, and an optional menu item must be present in its order lines. Public lists are paginated with rating aggregates. Owners may reply only to their own restaurant's published reviews; customers may report reviews; admins may moderate publication. Review image URLs are limited to the Cloudinary host. The delivered order relation represents verified purchase and is not user-editable.

### Coupons

Django validates active period, restaurant scope, minimum subtotal, first-order eligibility, global/per-customer usage limits, discount cap and amount. Checkout locks the coupon row, reserves usage and records a redemption in the checkout transaction. The preview is advisory; checkout rechecks and calculates the final total server-side. Free delivery is handled separately from item discounts. Admin coupon APIs and dashboard controls are role-protected.

### Preferences and inventory

Customer APIs store explicit cuisine/diet/price preferences, restaurant/item favorites, recent item views, and saved delivery addresses. Customers can clear preferences and view history; recent search history has its own clear endpoint. Optional item stock is checked and decremented with row locks during checkout, and zero stock marks the item unavailable. Restaurants may set restaurant-provided dietary tags and daily availability times. Checkout handles overnight schedule windows; the public menu SQL filter currently supports same-day windows only.

### Metric definitions

- Owner net food revenue is delivered subtotal less coupon discount, excluding delivery fee; only COD-payable and paid online deliveries count. Average order value uses final eligible order totals divided by eligible delivered orders.
- Cancellation rate is cancelled/rejected orders divided by all orders in range. Repeat customers have more than one eligible delivered order. Peak hours group by order creation hour. Satisfaction averages published restaurant ratings.
- Admin gross sales uses eligible delivered food subtotal less discounts. Platform revenue applies the configured commission. Delivery completion rate excludes cancelled and restaurant-rejected orders from its denominator. All numbers come from current database aggregates; charts are not seeded.

### Phase 5 endpoints

| Method/path | Purpose |
| --- | --- |
| `GET /api/v1/recommendations/` | Personalized, prior-order, trending, similar dish, popular restaurant, and budget sections; `?section=` selects one. |
| `GET /api/v1/menu-items/{id}/similar/` | Content-similar available dishes. |
| `GET /api/v1/search/?q=...` | Restaurant/menu search with parsed dietary, cuisine, and price intent. |
| `GET /api/v1/search/suggestions/?q=...`, `GET /api/v1/search/trending/` | Observed suggestions and 7-day search activity. |
| `GET/DELETE /api/v1/search/recent/` | Current customer's recent searches/clear action. |
| `GET/PATCH/DELETE /api/v1/customer/preferences/` | Own dietary, cuisine, and price preferences. |
| `GET/POST/DELETE /api/v1/customer/favorites/` | Own restaurant/item favorites. |
| `POST/DELETE /api/v1/customer/viewed-items/` | Record recent item views (up to 50 per request) or clear history. |
| `GET/POST/DELETE /api/v1/customer/addresses/` | Own saved delivery addresses. |
| `POST /api/v1/coupons/preview/` | Preview coupon against current cart. |
| `GET/POST /api/v1/admin-dashboard/coupons/`, `PATCH /{id}/` | Admin-only coupon listing, creation, activation and limited edits. |
| `GET /api/v1/reviews/?restaurant=&item=&rating=&sort=&page=` | Paginated public reviews and rating aggregates. |
| `POST /api/v1/reviews/{id}/reply/`, `POST /api/v1/reviews/{id}/report/`, `GET/PATCH /api/v1/admin-dashboard/reviews/` | Owner replies, customer reports and admin moderation. |
| `GET /api/v1/owner/analytics/?since=YYYY-MM-DD&until=YYYY-MM-DD` | Owner-scoped business aggregates; `format=csv` exports the range. |

### Dependencies and setup

Added backend requirements: `scikit-learn` and `rapidfuzz`. Pandas/NumPy were not added directly because these paths do not need dataframe or direct array APIs. There are no new environment variables. Schema additions across menu/orders/reviews and three new apps require additive local migrations. Django was unavailable here, so migrations were not generated. Once requirements are installed, generate and inspect migrations before applying them to a backed-up development database:

```cmd
cd backend
py manage.py makemigrations accounts restaurants menu cart orders delivery reviews notifications payments personalization discovery coupons
py manage.py makemigrations --check --dry-run
py manage.py migrate
py manage.py check
py manage.py test apps.personalization apps.discovery apps.coupons apps.reviews apps.restaurants
py manage.py test
```

Then run `npm install`, `npm run check`, and `npm run build` from `frontend`. Existing demo restaurant/menu data exercises cold-start, cuisine, vegetarian, and budget cases. `seed_intelligence_demo` optionally inserts clearly labelled delivered orders for `customer@foodrush.test` only when DEBUG=true; these demonstration records will appear in local recommendations and analytics and are not real business data.

### Known limits and verification

The current frontend includes customer favorites, preferences/address management, and delivered-order review submission, plus owner review replies. Django checks, migrations, automated backend tests, PostgreSQL/Redis integration, and live browser workflows still require local runtime verification. No recommendation accuracy, business uplift, or performance benchmark is claimed. Public customer review browsing and admin review moderation UI are not currently routed; APIs exist but are not represented as completed screens. Admin coupon controls expose basic creation and activation; advanced expiry, usage caps, restaurant scope, first-order, and free-delivery configuration remain limited in the UI. Owner menu creation accepts stock quantity, but stock editing and low-stock alerts need more UI. Search suggestion dropdown and location-aware trending remain future work.
