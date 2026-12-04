# FoodRush frontend completion checkpoint — 2026-12-01

**Online payment integration is postponed. FoodRush supports demo-only order placement without collecting real payments.**

This execution completed the highest-priority payment policy, checkout/session fixes and WebSocket lifecycle fixes. It did not complete the entire requested browser/user-experience certification. Earlier 133/21 API checks and the user's reported 60 Django tests are historical evidence, not results of this execution.

## Continuation verification � 2026-12-02

The user reported that frontend and backend services had been restarted. Current-session verification found:

| Check | Result |
| --- | --- |
| Browser visual/functional QA | BLOCKED: computer-use browser host returned `The browser access host is unavailable`; no screenshot or UI interaction was possible. |
| Frontend service | Not verified. HTTP to `localhost:5174` timed out; no listener was found on port 5174. |
| Backend service | Responded on `127.0.0.1:8001`, but `/api/v1/health/` returned 404; this path is not established as the configured health URL. |
| `npm.cmd run check` | PASS (TypeScript). |
| `npm.cmd run build` | PASS (Vite 8.4.0, 1654 modules). |
| `node --test scripts/auth-session.test.cjs scripts/realtime.test.cjs` | PASS: 12 tests, 0 failures. |
| Django checks/tests | BLOCKED: `backend/.venv_old/Scripts/python.exe` does not resolve as an executable; no usable Python command is available. |
| Four-role, checkout, order tracking and live WebSocket flows | UNVERIFIED; requires browser and working Django test/runtime environment. |

The reference contact sheet at `references/frames/contact-sheet.jpg` was visually inspected. It shows The Wok�s magenta food menu, plate-centered animation, category browsing and dining imagery. A screenshot comparison with FoodRush could not be made because browser access was unavailable. No frontend source changes were needed based on reproducible evidence. No database reset, commit, push or deployment occurred.
## Architecture and route inventory

The existing React Router application uses AuthProvider, customer ProtectedRoute, operational RoleRoute, DashboardShell and lazy-loaded pages. BrowsePage is eager-loaded. Shared DishCard, DinnerTable, MenuBook, DiningExperience, FoodImage and StorefrontHeader remain intact. No replacement frontend, image regeneration or unrelated redesign was performed.

| Route / area | Current status | Inspection / change / remaining verification |
| --- | --- | --- |
| `/` homepage, discovery, search | Implemented but unverified | Existing API-driven sections preserved; rendered interactions and error states need browser pass |
| `/restaurants/:slug` | Implemented but unverified | Category/menu/customization requests retained; browser test authored for a customized dish |
| `/register`, `/login` | Partially working | Password visibility added; session refresh logic unit-tested; registration/login UI awaits browser execution |
| `/cart` / checkout | Implemented but unverified | Explicit demo ordering, disabled online radio, synchronous duplicate-submit lock, address deduplication, account management link |
| `/account` | Implemented but unverified | Address edit/cancel added using existing label-keyed upsert; coordinates preserved; delete/preferences retained |
| `/favorites` | Implemented but unverified | Existing customer-scoped integration preserved; no new runtime claim |
| `/orders`, `/orders/:id` | Implemented but unverified | Demo language and discount row; existing server status/timeline/map/cancellation/review preserved |
| `/payments/:id/:outcome` | Coming Soon / historical read only | Route outcome no longer drives a success claim; no polling or retry-payment action; server history only |
| `/owner` | Implemented but unverified | Failed menu/category submissions retain input; order list refresh on notifications with polling fallback |
| `/partner` | Implemented but unverified | Assignment refresh on notifications with polling fallback; unsaved profile fields not overwritten by background refresh |
| `/admin-dashboard` | Implemented but unverified | Existing tabs, API-driven values and role guard preserved; full action/browser audit pending |
| Notification bell | Implemented but unverified | Deduplicated notification IDs, toast timeout cleanup, HTTP fallback polling |
| Socket/session lifecycle | Working and tested at unit level | Twelve source-executing regression tests; live event delivery is unverified |
| Online payment | Coming Soon | Frontend initiation removed; backend mutations disabled by default; new Django guards not executed here |

This is a source-level route inventory, not a claim that every visible control was clicked. No blanket completion percentage is assigned.

## Bugs and fixes

| Bug / root cause | Fix | Evidence |
| --- | --- | --- |
| Checkout still initiated postponed payment flows | Removed SDK loader/initiation from React; Coming Soon notice; order creation rejects online method; payment mutation views deny requests before processing | TypeScript/build passed; new Django guard tests authored, unexecuted |
| Double submit could occur before state rerender | Synchronous checkout ref lock alongside disabled button | Compile passed; browser double-click regression authored, unexecuted |
| Re-saving an address duplicated its rendered row | Replace same ID in checkout list | Source reviewed; browser pending |
| No explicit saved-address edit action | Edit fills existing form, immutable label identifies existing record, coordinates retained, cancel action provided | Compile passed; API/UI integration pending |
| Owner inputs cleared after API failure | Mutation returns success boolean; clear fields only after success | Compile passed; failure-path browser test pending |
| Old socket close callback cleared replacement connection | Socket identity checks and detached stale callbacks | Unit test passed |
| StrictMode mount/unmount opened repeated sockets | 150ms idle teardown window for replay/route reuse | Unit test passed |
| New subscribers bypassed reconnect timers | Single tracked reconnect timer and guarded creation | Unit test passed |
| Failed handshakes reset backoff on TCP open | Reset retry count only after authenticated message; exponential 800ms–30s backoff | Unit test passed |
| Late subscriber showed disconnected state | Immediately publish current authenticated state; deduplicate order/notification topics | Unit tests passed |
| Auth rejection could loop refresh/reconnect | One refresh attempt per unsuccessful authentication sequence; forbidden subscription stops retries | Unit test passed |
| Sign-out left a private socket alive | Auth event closes connection, resets subscriptions and connects only with current token | Unit test passed |
| Temporary refresh HTTP failure signed users out | Only invalid refresh 400/401 clears session; outage keeps credentials | Unit test passed |
| In-flight refresh could restore logged-out credentials | Compare original refresh token with current session before writing/clearing | Unit test passed |
| Notification duplicates / timers outlived component | Bounded ID deduplication and timer cleanup | Compile passed; live delivery pending |
| Operational order lists did not follow incoming alerts | Background notification refresh and 30-second HTTP fallback; retain current data | Compile passed; cross-role live testing pending |

## Payment implementation details

`ONLINE_PAYMENTS_ENABLED = False` is a product setting, not an environment opt-in. Default order creation rejects `online`. Payment creation, verification, webhook, simulation and failure-report writes are denied. Existing future integration is retained behind this setting; isolated legacy regression tests explicitly override it. No gateway credentials were requested, no SDK downloaded, and no provider or payment request was made in this run.

The legacy `cash_on_delivery` / `pay_on_delivery` stored values are retained to avoid a migration or changing the order lifecycle. The UI labels these as demo orders with no payment collection. Existing historical online orders/transactions were not rewritten. Historical unpaid online orders may remain non-processable by owners under the existing paid-before-accept rule; their resolution is a separate migration/product decision. Newly created demo orders follow the normal delivery state machine without payment.

## Actual verification

| Command / tool | Result |
| --- | --- |
| `npm run check` (using explicit npm prefix) | PASS after all changes |
| `npm run build` | PASS after all changes; Vite 8.4.0, 1654 modules, 2.22s |
| `node --test scripts/auth-session.test.cjs scripts/realtime.test.cjs` | PASS: 12 tests, 0 failures |
| `python manage.py test --settings=config.demo_settings` | BLOCKED: Python command not found |
| `python manage.py check --settings=config.demo_settings` | BLOCKED: Python command not found |
| Updated four-role HTTP runner | BLOCKED: `ECONNREFUSED 127.0.0.1:8001`; report `qa-1796140528362.json`, zero checks passed, six dependent scenarios unable to run |
| Frontend HTTP | `http://localhost:5174/` returned 200; not a visual check |
| Browser host | Unavailable; no browsers/viewports tested, no screenshots captured |
| Playwright dependency installation | Failed: `EACCES` fetching `https://registry.npmjs.org/@playwright%2ftest` |
| Browser suite invocation | BLOCKED: `MODULE_NOT_FOUND` for `frontend/node_modules/@playwright/test/cli.js` |

No privilege escalation or security settings changes were attempted. Playwright was not added to the dependency manifest because installation failed. New `.mjs` config/spec files are outside TypeScript's `src` include and remain unexecuted. The first unit-test attempt used an unavailable TypeScript compiler API; the harness now uses Node's built-in type stripping, requires Node 24, and passed. An initial npm command from the wrong directory failed; the explicit frontend-prefix checks above succeeded.

Measured bundle: main JS 332.53 kB (103.43 kB gzip); cart chunk 10.22 kB; historical-payment page 1.40 kB. Route splitting is preserved. No Lighthouse, CLS, image/network or browser performance measurement was performed. Simulated socket tests are deterministic state-machine tests, not actual network event delivery.

## Reusable browser tests authored

`frontend/e2e/customer.spec.mjs` and `frontend/playwright.config.mjs` cover:

- Isolated database marker and backend health preconditions.
- Register, password visibility, restaurant menu, Large Paneer tikka customization, cart persistence, Coming Soon radio, demo checkout double-click, server totals and history.
- Assertion that no payment initiation request occurs.
- Invalid-credentials error display.
- Homepage overflow/screenshot checks at 360, 390, 768, 1024, 1440 and 1920 pixels.

All are **unexecuted**. Locators and assumptions must be verified when the browser runner is available. The suite creates uniquely named QA accounts/orders and never deletes existing data. It attaches record IDs for scoped manual cleanup; automatic cleanup is intentionally not implemented. Trace/screenshot output directories are ignored by Git.

## Exact continuation checklist

1. Start the demo backend with the working Windows Python environment; rerun Django checks and complete suite, including new postponed-payment guards. Do not reset/reseed.
2. Run the updated `qa-demo-journeys.cjs` and `qa-demo-security.cjs`. They now assert payment is blocked rather than simulate payment success. Investigate every failing response.
3. Install Playwright normally and run the authored customer tests; fix any real selector/UI errors before expanding coverage.
4. Implement remaining browser owner, partner and admin workflows using separate contexts and test-specific records. No browser tests for those roles have been authored in this pass.
5. Verify real authorized `order.update` and `notification.new` events, cross-role propagation, invalid tokens, foreign-order denial, network recovery and polling. Handshake alone is insufficient. Check denied-subscription recovery after navigation.
6. Click every homepage/header/footer/table/menu/book action. Audit all filters, favors/reviews, failed uploads, empty/error/retry states. Existing working premium sections have not been exhaustively exercised.
7. Verify address edit/default/delete behavior, concurrent saves, coupon changes, offline checkout and duplicate submission against the running API. Implement durable checkout idempotency if required for ambiguous network retries; the current fix covers local double clicks plus the existing server cart transaction, not a persistent idempotency-key protocol.
8. Review admin forms and owner menu editing/category flows for stale requests, errors, mobile tables and accessible confirmation dialogs. Existing browser prompt/confirm dialogs remain; a comprehensive custom-dialog focus audit is pending.
9. Test all requested viewport sizes, touch/keyboard controls, reduced motion, focus and contrast. Do not claim responsive completion from CSS inspection alone.
10. Investigate frontend console errors and measure Lighthouse/CLS/network/image performance only with actual browser tools. Keep no fabricated metrics.

## Windows CMD commands

Backend (use the working Python environment, not broken `.venv_old`):

```bat
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush\backend
python manage.py check --settings=config.demo_settings
python manage.py test --settings=config.demo_settings
python manage.py runserver 127.0.0.1:8001 --settings=config.demo_settings
```

Frontend in another CMD window:

```bat
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush\frontend
npm run check
npm run build
set "VITE_API_BASE_URL=http://127.0.0.1:8001/api/v1"
npm run dev -- --port 5174 --strictPort
```

Checks with servers running, separate terminal:

```bat
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush
node --test scripts/auth-session.test.cjs scripts/realtime.test.cjs
node scripts/qa-demo-journeys.cjs
node scripts/qa-demo-security.cjs
cd frontend
npm install --save-dev @playwright/test
npx playwright install chromium
npx playwright test --config playwright.config.mjs
```

No new dependency is needed for the Node regression tests. Browser installation is a remaining local step, not an instruction to bypass security restrictions. See `frontend-files-changed.txt` for this execution's file list. No commits, pushes, deployments, database resets or asset replacement occurred.


## Live visual QA continuation — 2026-12-02

Chrome's native window and device toolbar were used because the browser automation host was unavailable. The live homepage was visually inspected at 390px, 768px and 1440px. At 390px the header condensed to icons and a menu button; the headline, search, photographic dinner table and featured dish card stayed within the visible column. At 768px the hero and meal builder formed a compact two-column layout. At 1440px the full navigation, food table and featured dish card were visible. These observations cover the top sections, not every scroll position or an automated overflow measurement.

Mango Tree Kitchen was visually inspected at 390px. Its hero image and menu book rendered, and selecting Curries and bowls changed the chapter from From the tandoor to chapter 2 of 3 with the corresponding dishes. The 390px cart rendered existing items, delivery form and the disabled Online Payment — Coming Soon choice. The customer account rendered preference and address forms. The current customer session's /orders page displayed its empty state. Opening /owner as that customer returned to the homepage, consistent with the role guard. Owner, partner and admin dashboards, order tracking, full checkout submission, search, featured-dish clicks and live WebSocket delivery were not exercised in this browser pass.

The reference frames show The Wok's saturated magenta split hero, large plated dishes and a card-led dining section. FoodRush retains its original warm paper/brown identity, with a photographed rotating dinner table, large serif heading, featured dish controls and a chapter-based menu book. The live 1440px screenshot exposed a three-line wrap in the hero heading (Dinner / is / served.). frontend/src/styles-dining.css now reduces that heading size above 1100px; a second live screenshot confirmed the intended two-line layout (Dinner / is served.). No other visual defect was confirmed.

After that CSS change, npm.cmd run check and npm.cmd run build both passed (Vite 8.4.0, 1654 modules). The previous 121/121 journey, 21/21 security, 240/240 image HTTP and 12/12 session/realtime results remain historical results from the immediately preceding pass; they were not repeated after the CSS-only change.

The saved backend/.venv_old/pyvenv.cfg points to C:\Users\Lenovo\AppData\Local\Programs\Python\Python314\python.exe. Running its Scripts/python.exe --version failed with "did not find executable ... Access is denied". Command discovery for Python, uv and conda, common install locations and Python registry keys revealed no usable interpreter in this shell. Django system checks and tests therefore remain unexecuted here. The running API and prior live journey results do not replace those checks. No virtualenv or database was removed or reset; no commit, push or deployment occurred.
### Django environment resolution and final test result

The initial full Django suite ran 62 tests with one error before test execution: Razorpay 2.x imported pkg_resources, which was absent from the saved virtualenv. The virtualenv Python itself was usable when run outside the managed shell sandbox. Installed setuptools 80.9.0 into that existing environment and added setuptools>=80,<81 to backend/requirements.txt. The isolated failing payment test then passed. A fresh full run completed: 62 tests, 0 failures, 0 errors (163.289 seconds), and Django system check reported no issues. Django created and destroyed only its temporary test database. The Razorpay deprecation warning remains upstream; it did not fail tests. No real payment was attempted.

Remaining manual browser QA: exercise search, dish carousel clicks, restaurant card links, mobile menu open/close, menu book keyboard controls and reduced motion; submit a demo checkout and confirm order history/tracking; sign in as owner, partner and admin to inspect their dashboard layouts and actions at 390px, 768px and 1440px; observe a real cross-role WebSocket order update. These interactions were not certified by this browser pass. The earlier live HTTP journey verifies API behavior, not rendered dashboard behavior.
## Final end-to-end browser and live-event QA — 2026-12-02

This section supersedes the earlier “remaining manual browser QA” list for the workflows exercised below. Existing uncommitted project work was preserved. Only the marked local demo database received two new, isolated QA customer orders (#20 and #21); no reset, deletion, commit, push, deployment or live payment occurred.

### Actual browser results

- Registered `isolated-qa-customer` through the rendered form, then signed in again after a partner logout. Mango Tree Kitchen's restaurant image and chapter menu rendered. Expanding Paneer tikka, selecting Large, and adding it displayed the ₹284 estimate and the cart confirmation. The cart showed the Large option; increasing quantity to 2 and decreasing to 1 updated the count. The demo checkout showed a ₹284 item total, ₹20 delivery fee and ₹304 total; Online Payment — Coming Soon was disabled. Submitting the demo form created order #20 and opened its tracking page. The demo payment transaction count for that order was 0.
- A second scoped QA order (#21) was created through the same local demo API to exercise dashboard controls. In the rendered owner dashboard, selecting Mango Tree Kitchen exposed #21; Accept, Start prep and Ready for pickup advanced it to `ready_for_pickup`. In the rendered partner dashboard, #21 appeared as Offered; Accept delivery, Confirm pickup, Start delivery and Confirm delivery completed it. The partner history then showed #21 as delivered with ₹16 simulated earnings.
- The customer order list displayed #20 and #21 as Delivered. Opening #21 showed the full seven-step history, partner identity, ₹304 demo total and no payment collected. Partner Sign out returned to the login form. Admin Overview displayed 20 orders at the time observed; its Orders table displayed #20 and the QA customer, and its Users section displayed role/status/approval controls. Local API checks denied customer access to owner orders and admin summary.
- A live RFC 6455 client subscribed as the QA customer to order #20. It received actual `order.update` payloads for owner accepted, preparing and ready states, assignment, partner picked up, out for delivery and delivered. All 22 assertions in `scripts/qa-live-order-events.cjs` passed. The customer browser tab did **not** visibly change from Placed while it was backgrounded during those transitions; rendered live propagation without a refresh is therefore **not certified**. On a fresh visit, customer tracking displayed the delivered state. The live client required the permitted frontend Origin header; the server returned HTTP 101 with that header.

### Visual and responsive observations

- At roughly 1440px, owner overview/orders, partner dashboard, admin overview/orders and customer order history/tracking rendered with their controls and images. At 390px, owner Orders showed a narrow header and horizontally scrollable table; partner profile and delivery cards stacked; admin Orders used a horizontally scrollable table; customer tracking used an internal horizontal progress scroller. The partner profile initially had no visible input boundaries. After the CSS change, desktop and 390px screenshots showed distinct bordered inputs, and the mobile fields and Save button stacked cleanly.
- The admin Orders tab initially blanked the app. Chrome console reported `StatusBadge` reading `replace` from undefined. The view rendered stale Overview activity rows as Order rows during tab switching. `AdminDashboard.tsx` now clears rows and gates rendering until the requested tab has loaded, and `StatusBadge` handles a missing status defensively. A browser retest rendered order #20 in the admin table at desktop and 390px.
- `styles-dashboard.css` now gives partner fields clear labels, borders and focus outlines, plus narrow-width containment for dashboard headers and content. Owner 390px after this containment change and exact 768px dashboard screenshots were not separately rechecked; earlier owner desktop and narrow-window observations do not certify every viewport.

### Final regression and remaining limits

- After the frontend fixes: `npm.cmd run check` passed; `npm.cmd run build` passed (Vite 8.4.0, 1654 modules); 12/12 session/realtime Node tests passed. Final `manage.py check --settings=config.demo_settings` reported no issues. The full Django suite (62/62), live API journeys (121/121), security (21/21) and image HTTP (240/240) remain the passing results from the preceding checkpoint; no backend application code changed in this pass, so those suites were not repeated.
- The live client verifies cross-role WebSocket payloads, but a foreground browser tracking page responding to an event without refresh remains unverified. Exact 768px views for every dashboard, every admin edit form, owner menu editing, search/filter edges and reduced-motion interaction were not exhaustively browser tested. Do not treat those as passing browser checks.
- Files added/edited in this pass: `frontend/src/pages/AdminDashboard.tsx`, `frontend/src/styles-dashboard.css`, `scripts/qa-live-order-events.cjs`, `scripts/qa-create-browser-order.cjs`, and this checkpoint. The earlier CSS heading adjustment and backend requirements change remain preserved.
### Viewport retest and precision note

After the dashboard CSS fix, the owner Orders view was reopened at a 390px emulated viewport: the header, restaurant selector and tabs remained visible, while dense order columns used the table's internal horizontal scroller. It was also inspected at an emulated 768px viewport: the heading, selector, tabs and table remained within the page, with the table retaining its own horizontal scroll. The wide dashboard screenshots described above were taken in a maximized Chrome window about 1536px wide; they were not a precisely emulated 1440px dashboard check. The earlier homepage check was an exact 1440px viewport. Exact 768px inspection of the other role dashboards remains unverified.
### Tracking return and final frontend regression

A third isolated QA order (#22) was created in the marked local demo database to retest a backgrounded customer tab. The customer opened its tracking page at Placed, then that tab was backgrounded while the live QA runner advanced the order through owner and partner states. The runner again passed 22/22 assertions and received seven actual `order.update` status/assignment payloads; the order had zero payment transactions. Returning to the existing customer tab without reloading displayed Delivered and the full history. This verifies that the rendered page catches up on return, but does not isolate which update path (WebSocket callback or visibility refresh) supplied the final state. `OrdersPage.tsx` now refreshes when a hidden tab becomes visible and periodically while visible (30 seconds with a live socket, 12 seconds otherwise), so a missed background event will be reconciled. The delivered page also showed an obsolete ETA chip; it is now hidden for terminal states. A fresh browser accessibility inspection after hot reload showed Delivered with no ETA text.

After these tracking changes, `npm.cmd run check`, `npm.cmd run build` and `git diff --check` all exited 0. No backend application code changed; the prior full Django 62/62 result and this pass's clean Django system check remain the backend results. This pass added `frontend/src/pages/OrdersPage.tsx` to the edited file list. QA orders #20, #21 and #22 and the isolated QA account remain in the local demo database for inspection; no user record was deleted or database reset.

### Portfolio audit, 4 December 2026

Chrome completed registration, customization, cart and demo checkout, owner preparation, partner delivery and a delivered customer review on a fresh temporary backend. The admin saw the delivered order and exercised publication and suspension controls. Checkout issued one order POST and zero payment requests on double-click. Homepage, populated checkout and operator dashboard landing pages passed page-width checks at 375, 390, 768, 1024, 1440 and 1920 px. Fixed clipped signed-in navigation at 1024 px and missing word spacing in the mobile hero.

The final local runs passed 74 Django tests, 15 Node tests, 11 Playwright cases and 121 additional HTTP assertions. TypeScript, the production build and Django system checks passed. Seven payment tests also passed separately with the declared SDK wheel. Regression fixes cover non-vegetarian searches and the visibility of withdrawn catalog content in personalization and public reviews. The deployed public API returned 10 restaurants and 110 available dishes. Hosted cross-worker Redis delivery, private production configuration, PostgreSQL contention and a real image upload remain unverified. See the [portfolio QA report](../QA_REPORT.md) for evidence, changed files, anonymous screenshots and reproduction commands.
