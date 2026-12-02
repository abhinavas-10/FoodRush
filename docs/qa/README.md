# FoodRush four-role integration QA — 2026-12-01

## Result

Latest live journey: **133 HTTP checks passed, zero failed** (`qa-1796138388627.json`). Latest security run: **21 checks passed, zero failed** (latest `security-*.json`). These are real HTTP requests against the running loopback Django API, not browser end-to-end tests and not substitutes for the Django suite.

The SQLite disposable marker and API catalog were checked first. Each registered QA account was then confirmed in the exact `backend/foodrush-demo.sqlite3` file using a read-only connection. All payment attempts were confirmed as simulation. No database reset, migrations, production changes, commit, push or deployment occurred.

## Bugs reproduced and repaired

1. **Owner profile PATCH returned 500 with local catalog images.** `Restaurant.full_clean()` treated `/images/...jpg` as an invalid absolute URL. The API now accepts safe local image paths, retains URLField validation for other sources, and translates Django model validation errors to DRF 400 responses. Live profile PATCH now returns 200; traversal paths and invalid fees return 400.
2. **Anonymous review replies returned 500.** The view inherited AllowAny and accessed `AnonymousUser.role`. Explicit authentication now rejects anonymous requests with 401 before looking up reviews; existing owner/object checks remain.
3. **Non-finite menu prices returned 500.** Decimal parsing accepted NaN/Infinity before comparison/database operations. DRF DecimalField validation now enforces finite values and the existing 8-digit/2-decimal schema for both creation and editing, including discounts. NaN, positive/negative Infinity, excessive precision and out-of-range prices return 400.

Four Django regression test methods were added for these fixes. They are **not executed** because Python is unavailable in the managed shell. The running Django process reloaded the changes and the corresponding HTTP regressions passed.

## What the live tests exercised

| Area | Executed coverage |
| --- | --- |
| Customer auth | Registration, login, wrong password, refresh, logout, refresh revocation, public role-escalation prevention |
| Discovery | Restaurant listing, cuisine filter, dish search, restaurant detail and menu responses |
| Cart | Required customization validation, option pricing, client-price tampering ignored, quantity changes, invalid quantity, cross-customer protection, persistence across login |
| Addresses | Saved address creation and ownership isolation |
| Checkout | Address validation, server total equality, order creation, cart clearing, order history and ownership |
| Payments | Simulation only; server amount, pending-attempt reuse, failure/retry/success, duplicate rejection, cross-customer denial, forged callback cannot mark simulation paid |
| Tracking | HTTP order details and complete seven-state timestamped history |
| Owner | Login, profile update, menu creation/edit/availability, incoming orders, invalid transition, accept/prepare/ready, analytics matched to eligible database records |
| Partner | Login, automatic assignment, acceptance/pickup/out-for-delivery/completion, invalid transition, completed history and positive earnings |
| Admin | Login, user search/update, restaurant list/approval flag update, order monitoring, database-matched counts/financial totals |
| Roles | Customer forbidden from owner/partner/admin actions; owner/partner forbidden admin; second QA owner cannot edit foreign restaurant/menu; unassigned QA partner cannot act on/read private assignments |
| Reviews | Delivered-order review, duplicate prevention, foreign-order rejection, owner reply, public ratings response |
| Notifications | Persisted order notifications and cross-user update denial |
| Security | Anonymous reply denial, numeric input rejection, image traversal rejection, CORS allowed frontend and denied foreign origin, unconfigured webhook fails closed |

The admin approval test saves the existing approval flag; it does not certify every suspension/unpublished UI scenario. Analytics assertions compare API output to the current implementation's eligible database rows; they are not a comprehensive accounting audit of every coupon/refund combination.

## Commands and actual outcomes

- `node scripts/qa-demo-journeys.cjs`: final run 133 passed / 0 failed. Earlier failed reports are retained: profile validation failure, one transient server-reload connection refusal, and the successful 119-check intermediate run.
- `node scripts/qa-demo-security.cjs`: final run 21 passed / 0 failed. Earlier 6-pass/3-failure evidence and intermediate 9-pass report retained.
- `npm.cmd run check`: PASS.
- `npm.cmd run build`: PASS; Vite 8.4.0, 1654 modules, build 7.33 seconds. No frontend source redesign/changes.
- `git diff --check`: exit 0; existing line-ending warnings only.
- `python manage.py check --settings=config.demo_settings`: BLOCKED.
- `python manage.py makemigrations --check --dry-run --settings=config.demo_settings`: BLOCKED.
- `python manage.py test --settings=config.demo_settings`: BLOCKED.

Exact Python error: `python : The term 'python' is not recognized as the name of a cmdlet, function, script file, or operable program.` No privileged workaround was attempted. Process inspection was also denied. The existing externally started Django server remained usable after automatic reload.

Frontend has no configured lint or unit-test script. The served Vite API module was inspected over HTTP and contains `http://127.0.0.1:8001/api/v1`. This verifies configuration, not rendered UI interaction.

## Data retained

QA runs created six new customer identities (one temporarily exercised owner and partner roles), six orders (IDs 11–16), two unavailable QA menu items (121–122), two delivered assignments and two labelled reviews. Latest delivered order: 15. Latest simulated-paid order: 16. Earlier test orders remain for inspection; online paid orders were not cancelled or refunded. Test-only role changes were restored to customer. No existing accounts were elevated and no existing records were deleted. The seed catalog remains intact; QA records naturally affect demo totals. Credentials/tokens are not written to reports.

## Remaining verification and deployment blockers

- Full Django regression suite and migration drift checks require the normal working Python environment.
- Browser automation reported `The browser access host is unavailable`. Desktop/mobile ordering, focus, visual states, carousel/menu interactions and reload stability were not tested.
- WebSocket authentication/broadcast/reconnection and Redis were not exercised in this pass. Tracking was tested through HTTP; source uses after-commit broadcasts and a polling fallback.
- Razorpay HMAC success/invalid-signature and duplicate signed webhook tests exist but could not run. No Razorpay credentials/provider calls were used. A forged callback rejection for a simulation is **not** a Razorpay cryptographic verification test.
- Cloudinary uploads, network-disconnection UI, concurrent checkout/assignment behavior on PostgreSQL and refunds need separate verification.
- Source/config scan found no live Razorpay/Stripe-key or private-key-header matches in the checked frontend source/backend config/example files. Only example env files are tracked. This limited scan is not a comprehensive secret audit. Never deploy the demo settings/accounts, SQLite database or debug server.
- Public default DRF permissions still require per-view review for any future endpoint. JWT tokens are held in sessionStorage; preventing XSS remains essential. No production security certification is claimed.

## Windows CMD next steps

Use the existing functioning Python environment in a normal CMD window. Do not activate the broken `.venv_old`, reset a database or reseed:

```bat
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush\backend
python manage.py check --settings=config.demo_settings
python manage.py makemigrations --check --dry-run --settings=config.demo_settings
python manage.py test --settings=config.demo_settings
python manage.py runserver 127.0.0.1:8001 --settings=config.demo_settings
```

In another terminal:

```bat
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush\frontend
set "VITE_API_BASE_URL=http://127.0.0.1:8001/api/v1"
npm run check
npm run build
npm run dev -- --port 5174 --strictPort
```

Optional repeatable live tests (Node with `node:sqlite`; each journey creates additional labelled QA records and takes about 25 seconds; allow at least a minute between repeated runs to respect auth throttling):

```bat
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush
set "FOODRUSH_DEMO_PASSWORD=<your existing local seed password>"
node scripts/qa-demo-journeys.cjs
node scripts/qa-demo-security.cjs
```

## Manual browser checklist — all pending

At 1440x900 desktop and 390x844 mobile:

1. Register/login, reload, search/filter, open a restaurant and customize an item. Confirm the displayed unit price, quantity subtotal and delivery total against Network API JSON.
2. Change quantity, reload to confirm persistence, save/select an address, complete COD checkout; repeat with simulated online failure then retry/success.
3. Confirm history, notification bell and tracking update while owner accepts/prepares/readies and partner accepts/picks up/delivers. Check reconnect and polling with the socket disconnected.
4. Submit a delivered-order review; confirm a duplicate and another customer's order cannot be reviewed.
5. Test owner profile/menu/availability, partner completed deliveries, admin users/approvals/order analytics, including errors and forbidden routes.
6. Check keyboard navigation, focus, touch targets, loading/error/empty states, no horizontal overflow, and image stability after five seconds. Record actual results/screenshots before calling browser E2E complete.

See `files-changed.txt` for this task's exact source/report paths. Unrelated pre-existing working tree changes were preserved.
