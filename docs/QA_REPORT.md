# FoodRush portfolio QA

**Assessment on 4 December 2026: 82/100.** FoodRush is ready to demonstrate the four-role ordering workflow in interviews. Use the public deployment for browsing and the isolated local environment for an interactive order. The score gives 25/30 for functional coverage, 17/20 for interface and responsiveness, 15/20 for security evidence, 11/15 for production verification and 14/15 for documentation and reproducibility. The most significant open questions are hosted real-time delivery, PostgreSQL concurrency, and dependency findings.

## Test results

| Evidence | Executed | Passed | Failed | Scope |
|---|---:|---:|---:|---|
| Django | 74 | 74 | 0 | Isolated SQLite test database, including catalog, permissions, orders, stock, personalization, image decoding and review moderation |
| Node | 15 | 15 | 0 | Session, real-time client logic and image manifest |
| Playwright with Chrome | 11 | 11 | 0 | New local users, four roles, checkout, review and viewport assertions |
| HTTP journey assertions | 121 | 121 | 0 | Real HTTP requests to the isolated local Django service and checks against its marked database |

Totals are **100 automated test cases** and **121 additional HTTP assertions**. They overlap in feature coverage. The final suites had zero blocked or skipped cases. The production integrations that remain unverified are listed below. Historical security, image and socket results in the [previous checkpoint](qa/frontend-completion.md) are outside these totals.

Django system checks passed with zero issues. The local migration drift check found no changes. Frontend TypeScript and the production build passed. The project has no npm lint script. No production migration, account, catalog or order write was used for QA.

## Functional evidence

| Feature | Result and evidence |
|---|---|
| Registration, login, logout and persistence | Browser registration and auto-login, invalid password alert, operator logins, reload and logout passed. API tests covered email login, customer-only registration, refresh and invalidation after logout. Waiting for a real token to expire in the browser was **NOT TESTED**. |
| Browse, search, ratings and menu | Public list, detail, cuisine filter, dish search, prices, descriptions and image URLs verified. Django exercised budget, diet and typo search. Vegetarian and non-vegetarian queries now return distinct results. API and browser covered menu availability and required options. Full interactions with every filter control were **NOT TESTED**. |
| Recommendations and favorites | Django covered cold start, order-history preferences, similarity, saving favorites and hiding unavailable menu content. The favorites route rendered in Chrome. Recommendation quality has no measured accuracy score. |
| Cart and checkout | Chrome selected a large Paneer tikka, reloaded the cart, increased and decreased quantity, checked the bill, entered an invalid coupon and supplied a delivery address. Django covered stock, combined lines, empty cart, discount eligibility, server-side totals and redemption. Dedicated last-line removal UI was **NOT TESTED**. |
| Payment safety | Double-clicking checkout created one order (HTTP 201). Chrome observed zero provider/payment requests. The online-payment radio was disabled, and demo information was visible. The HTTP journey found zero payment transaction rows for the order. Django separately tested disabled mutations and historical payment behavior with simulated providers. |
| Account and history | Browser saved preferences and an address, reloaded preferences, opened history and tracked the generated order. The payment-history error state displayed an alert. Customer cancellation before acceptance passed in Django. |
| Verified reviews | Delivered customer submitted a five-star review in Chrome. Duplicate or unrelated-order reviews were rejected locally. Owner reply, reporting, moderation queue, hiding a review and hiding reviews for unpublished or suspended restaurants were tested through Django/HTTP. |
| Owner | Browser signed in, closed/reopened a restaurant, accepted the order, advanced preparation, marked ready and downloaded analytics CSV. Local API created and edited a dish, updated price/availability, read categories and checked revenue against stored rows. Invalid transitions and cross-owner access were rejected. Category CRUD, numeric inventory edits and rejection in the browser were **NOT TESTED**. |
| Delivery | Browser used a separate rider session to accept the assignment, confirm pickup, start delivery and mark delivered. API verified history, earnings and customer status history. Django covered assignment scope, skipping steps, reassignment and location consent. |
| Admin | Browser login, overview, unpublish/approve, suspend/restore and delivered order row passed. API exercised user lookup/update, changing roles and partner approval on a synthetic account, order listing and financial totals. Customer access to administration was denied. A separate review moderation UI was not identified. |
| Order events | The new browser run verified the customer saw Delivered after reopening tracking. The previous checkpoint separately records actual local WebSocket payloads on seven transitions and a background tab catching up. The current run did not isolate socket callbacks from visibility refresh or polling. Hosted cross-worker propagation is **NOT TESTED**. |

## Live deployment and performance

Read-only HTTPS requests reached the [Vercel frontend](https://food-rush-mu.vercel.app/) and [Render readiness endpoint](https://foodrush-api-uv6e.onrender.com/healthz/). The deployed client bundle pointed to the Render API, the public API allowed the Vercel origin, and a restaurant deep link returned HTTP 200. The health endpoint performed a database read. Host dashboards and database credentials were not accessed.

The public API returned **10 restaurants and 110 available dishes**, 11 per restaurant. All 110 entries had descriptions, positive prices and image URLs. The importer marks one dish unavailable per restaurant, consistent with the supplied inventory of 120. The private production table count was **NOT TESTED**. A mobile Chrome visit rendered Mango Tree Kitchen, menu chapters and Paneer tikka with six decoded images and no page error. An initial live heading wait timed out. The follow-up observation verified rendering but did not establish the reason for the timeout.

| Single observation | Result |
|---|---|
| Frontend HTTP / local Chrome live homepage | 460 ms to response headers / 1,590 ms to DOMContentLoaded |
| Backend health / public restaurant list | 407 ms / 355 ms |
| Restaurant frontend deep link | 85 ms |
| Sample full food image / preview | 144,559 bytes / 17,785 bytes, 523 ms / 589 ms |
| Production frontend build | 1,654 modules, entry JS 332.53 kB (103.44 kB gzip), orders chunk 166.59 kB (49.08 kB gzip) |

The sample preview used substantially fewer bytes. A single request pair cannot establish typical latency. Cold-start attribution, p95 latency, slow-network behavior, React profiler measurements, real-user Web Vitals, production query plans and an exhaustive N+1 audit are **NOT TESTED**.

## Visual QA

Chrome checked for page-level horizontal overflow at **375, 390, 768, 1024, 1440 and 1920 px** on the homepage, populated cart/checkout, and owner, partner and admin dashboard landing pages. Customer account, orders, tracking and favorites rendered during the workflow. Every individual tab, modal, route, focus order and screen-reader interaction at every width remains **NOT TESTED**. Dashboard test sessions checked for uncaught page errors. The tests do not certify every browser console message or transient network request.

Anonymous portfolio captures show the rendered application and contain no account details. [390 px mobile](screenshots/portfolio-390.png) · [1440 px desktop](screenshots/portfolio-1440.png)

## Confirmed defects and fixes

| Priority | Observed issue | Change and verification |
|---|---|---|
| P1 | Previously saved items or restaurants could remain visible in personalization after withdrawal from publication. | Restricted catalog queries to visible parents and eligible menu items. A regression checked the results after changing publication without deleting the underlying saved records. |
| P1 | Public reviews still appeared when their restaurant was unpublished or suspended. | A regression reproduced both states. The review list now applies parent publication and suspension before pagination and rating aggregation. Retested visibility and the normal moderation workflow. |
| P2 | Non-vegetarian search selected vegetarian results because the parser matched a substring. | Parse whole dietary terms first, then search the remaining text. Regression covers non-vegetarian and existing vegetarian behavior. |
| P2 | Signed-in desktop navigation clipped the order action on the 1024 px checkout. | Collapse navigation at the wider breakpoint. Populated checkout passed at all six widths. |
| P3 | The mobile hero joined two words when a desktop line break was hidden. | Preserved a separating space in the heading and recaptured the mobile homepage. |
| QA environment | Browser dependency was missing and immediately re-running API login journeys after browser logins triggered the local auth throttle. | Declared Playwright, added a temporary local database runner and respected the throttle window. The combined final run passed without weakening the limit. |
| Dependency maintenance | Installed Pillow 11.3.0 matched advisory records. | Updated to Pillow 13 and exercised actual PNG decoding and invalid-image validation locally. The version-specific advisory query returned no matches for 13.0.0 at check time. |

These changes are local. The live observations describe the deployed version at the time of inspection.

## Security, limits and release decision

Role and object scope, JWT logout invalidation, restricted registration, stock and price validation, disabled checkout payment calls and public catalog visibility have direct local test evidence. The configured auth rate limit was observed. The frontend source review found no direct use of React's raw HTML injection API. Configuration examples contain placeholders. These findings have narrower scope than a full security assessment.

The npm dependency audit reported zero findings at scan time. A fresh Python 3.14 virtual environment installed all declared requirements successfully and passed `pip check`. Its first audit identified three advisory records against setuptools 80.10.2 and listed 84.1.0 as a fix version. The project now requires `setuptools>=84.1`. A second clean install resolved setuptools 84.2.1 and Razorpay 2.0.1, passed `pip check` and `pip-audit` with no known vulnerabilities, and passed all 74 Django tests. A separate seven-test payment regression run in that same environment also passed. The clean-environment full run and payment tests use isolated SQLite settings and simulated payment providers.

Four integration checks were **blocked by credentials, environment or production-write restrictions**: authenticated production owner verification, private Neon identity/migration state and concurrent PostgreSQL locking, hosted Upstash cross-worker events, and a real Cloudinary upload. The readiness check does not establish any of those. Actual production DEBUG, cookie flags, CSRF behavior and host environment values were also **NOT TESTED**. Confirm rotation of the previously exposed Neon password in the provider dashboard. Never paste it into a report.

Local role inspection found fourteen customers and one each of owner, partner and admin in the existing demo database. Browser and HTTP write tests used separate accounts in a fresh temporary database. Public registration creates customers. The public site has no self-service owner registration. Live payments remain postponed. SQL injection, XSS and auth bypass have no comprehensive dynamic certification. Full accessibility conformance, live reviews of all dashboard subpages and a production load test also remain open.

## Reproduction, source changes and release

Run the following from the repository root in PowerShell. Use the demo settings for every Django command. The browser runner needs Vite on port 5174 pointing to loopback and port 8001 free. [Environment setup and exact deployment steps](DEPLOYMENT_GUIDE.md)

```powershell
Push-Location backend
& .\.venv_old\Scripts\python.exe manage.py check --settings=config.demo_settings
& .\.venv_old\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=config.demo_settings
& .\.venv_old\Scripts\python.exe manage.py test --settings=config.demo_settings
Pop-Location
node --test scripts/auth-session.test.cjs scripts/realtime.test.cjs scripts/image-manifest.test.cjs
Push-Location frontend
npm.cmd run check
npm.cmd run build
Pop-Location
$env:PLAYWRIGHT_CHANNEL='chrome'
powershell -NoProfile -File scripts/test-browser.ps1 -PythonPath backend/.venv_old/Scripts/python.exe -ApiJourneys
```

The commands below identify the files changed by this audit. Review all hunks, including any subsequent local edits, before approving a commit. Screenshots are anonymous homepage captures. The architecture and ER diagrams are in the [interview guide](INTERVIEW_GUIDE.md).

```powershell
git status --short --branch
git diff --check
git add -- README.md docs/QA_REPORT.md docs/DEPLOYMENT_GUIDE.md docs/INTERVIEW_GUIDE.md docs/qa/frontend-completion.md docs/screenshots/portfolio-390.png docs/screenshots/portfolio-1440.png
git add -- backend/apps/discovery/views.py backend/apps/personalization/services.py backend/apps/personalization/tests.py backend/apps/personalization/views.py backend/apps/reviews/tests.py backend/apps/reviews/views.py backend/apps/restaurants/test_owner_dashboard.py backend/requirements.txt
git add -- frontend/e2e/customer.spec.mjs frontend/e2e/roles.spec.mjs frontend/package.json frontend/package-lock.json frontend/playwright.config.mjs frontend/src/components/DiningExperience.tsx frontend/src/styles-storefront.css scripts/test-browser.ps1
git diff --cached --check
git diff --cached --stat
git commit -m "fix: verify FoodRush ordering and correct catalog visibility"
```
