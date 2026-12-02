# FoodRush Phase 5 implementation plan

## Existing foundation

The repository already has Django apps for accounts, restaurants, menu, cart, orders, delivery, reviews, notifications, and payments, plus a React/Vite customer and role-dashboard UI. Phase 4 adds WebSockets, location tracking, and test-mode payments. Phase 5 will extend these contracts and preserve the existing order/cart models. The working tree contains uncommitted Phase 3/4 changes; these are preserved.

## Incremental work

1. **Verify baseline:** inspect existing models, routes, tests, package scripts, seed command, migrations, and Git state; attempt required checks before changing code. Resolve source-level blockers that can be addressed without installing external packages.
2. **Data foundation:** add modular personalization/search/coupon apps; add optional menu dietary, stock, and schedule metadata; add favorite, preference, view, coupon, redemption, review item/reply/report fields with additive migrations only.
3. **Recommendation and search:** implement data-backed popularity/content recommendations, cold-start fallback, similar items, co-order candidates when enough transactions exist, PostgreSQL full-text search with SQLite fallback, fuzzy typo ranking, parsed dietary/cuisine/price intent, suggestions, and recorded trend activity.
4. **Customer personalization and promotions:** expose owned favorites/preferences/history, and transactional coupon validation/redemption integrated with checkout's server-side totals.
5. **Reviews and inventory:** enforce delivered-order eligibility and uniqueness for restaurant/item reviews, owner replies, customer reports and admin moderation; lock and validate stock at checkout.
6. **Analytics:** extend owner/admin aggregates from completed, eligible database records; add range filters and CSV export without leaking customer PII.
7. **UI and seed data:** wire search and recommendation sections to APIs, customer favorites/preferences, coupon application, review flows, and analytics controls. Mark demo data as seed-only and ensure seeds are idempotent.
8. **Verification and documentation:** add targeted tests, run Django checks/tests and frontend checks/build where dependencies exist, document commands, schemas, endpoints, metric definitions, algorithms, limits, and exact blockers.

## Safety constraints

- Never replace or delete user data; model changes must be additive and migrations reviewed.
- Recommendation output uses observed order/menu/review data; demo seed records are explicitly development data.
- No claimed model accuracy or synthetic business analytics.
- Nutrition/diet claims are only emitted when supplied by a restaurant.
- Coupon arithmetic is server-side, non-negative, and locked during redemption.
- No secrets, paid AI API, real payment, commit, push, or deployment.

## Initial verification findings

- Git branch is `main`; `origin` points to the requested GitHub repository.
- Working tree is already modified with Phase 3/4 changes; do not reset it.
- Django command could not start because the `py` launcher is unavailable in this environment.
- Frontend check script exists (`tsc --noEmit`) but `tsc` is unavailable because frontend dependencies are not installed.
- The repository currently has no generated Django migration files; runtime model drift cannot be checked until Django dependencies are installed.
