# Phase 4 implementation plan

## Existing architecture and readiness

The project already has a single Django order lifecycle, owner/partner/admin APIs, customer checkout and order detail UI, JWT session storage, and ASGI entry point. Phase 4 will extend those implementations instead of introducing parallel order or payment flows. The order and delivery APIs are synchronous DRF endpoints, so transaction commits will publish events through a Channels layer; clients will continue to use REST as their source of truth and polling fallback.

Prior local verification found that Phase 3 dependencies are absent (`django` and frontend `tsc`/Vite are unavailable); Python source compilation and JSON parsing worked, but runtime checks and tests could not run. The current checkout only supports COD, and there are no generated Django migrations in the repository. This remains a verification and schema migration gate.

## Incremental implementation

1. **Infrastructure:** add Channels, Redis channel layer with local in-memory fallback, JWT-authenticated order WebSocket, Docker Compose for local PostgreSQL/Redis, and on-commit event publishing.
2. **Persistence and security:** add payment transaction/webhook event, notification/preference, and delivery location models; scoped APIs and idempotency; database transaction/locking around state changes and payment reconciliation.
3. **Payment flow:** retain COD and add backend-created Razorpay test orders, signature and webhook verification, safe DEBUG-only simulation, retry/history, and server-calculated amounts.
4. **Delivery tracking:** add optional restaurant/customer/partner coordinates with consent, authorized partner location update and development-only simulated route, Leaflet/OpenStreetMap page, and no public location API.
5. **Customer experience:** integrate order detail WebSocket with reconnect, connection state, polling fallback, live timeline/ETA, map, payment result/retry, reorder, notification bell/history/preferences.
6. **Verification and docs:** add Channels/payment/notification/ownership/idempotency tests; update architecture, README, environment examples, Windows commands. Generate and review additive migrations only when Django is available; do not fabricate unverified migration files.

## API and event outline

- Authenticated WebSocket: `/ws/orders/`; client authenticates in its first frame with its existing access JWT and requests an order subscription. The server checks order ownership before joining the order-specific group.
- Order detail adds payment summary, ETA/coordinates when available and is updated by the existing REST endpoints.
- Payments: `POST /api/v1/orders/{id}/payment/`, `POST /api/v1/payments/verify/`, `POST /api/v1/payments/webhook/`, `POST /api/v1/payments/{id}/simulate/` (DEBUG only), `GET /api/v1/payments/` and `/api/v1/payments/{id}/`.
- Location: authorized partner update and development simulation endpoints; coordinates only go to that order's customer and assigned partner.
- Notifications: `GET /api/v1/notifications/`, read/read-all actions and preference GET/PATCH.

## Safety constraints

No real payment processing or credentials; Razorpay is enabled only when explicitly configured with test keys. A browser callback cannot set a payment to paid without HMAC signature validation. Webhooks are signature-checked and uniquely recorded before idempotent order updates. The development simulator is server-side and DEBUG-gated. Location sharing requires partner opt-in and is only sent to authorized order participants. The public OSM tile service is used without a paid API; request volume and attribution follow provider policy.
