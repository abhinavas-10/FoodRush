# FoodRush frontend audit

Updated 2026-11-30. This describes source-level route and API coverage; it does not certify backend runtime behavior.

## Reference review

The Pesto Dribbble page is reachable and lists `#700802`, `#8C7D6D`, `#D0C2B3`, `#B33B13`, `#564434`, `#DED3CA`, and `#AD8B62`. Its primary artwork could not be opened from the image CDN, so this implementation uses the available palette and broad editorial food direction without claiming screenshot-level review or copying assets. [Reference page](https://dribbble.com/shots/17733071-Pesto-Burger-Food-Delivery-Restaurant)

## Routes and coverage

| Route/page | Current UI and integration | Audit note |
| --- | --- | --- |
| `/` Discovery | Restaurant listing, cuisine filters, search API results, recommendations, customer favorites | Cuisine cards, functional links, and responsive navigation are present. Local preview restaurants are explicitly labeled when the API is unavailable. |
| `/restaurants/:slug` Detail/menu | Restaurant and menu API, food options, viewed-item capture, cart add | Cloudinary transforms and image fallback are used. No separate dish-detail route; customization is on the menu. |
| `/login`, `/register` | JWT API and role-based redirects | Forms are present; auth runtime has not been exercised here. |
| `/favorites` | Customer-owned restaurant and food favorites | Customer page supports load, removal, error, and empty states. Favorite-dish responses omit restaurant slugs, so dishes have no destination link. |
| `/account` | Customer preference and saved-address APIs | Cuisine, dietary and price preference settings plus saved-address add/remove. Identity is read-only because there is no profile-update endpoint. |
| `/cart` | Cart, addresses, coupon preview, order creation, COD/test payment | Existing API workflows are preserved. No live payment mode. |
| `/orders`, `/orders/:id` | History, status tracking, map, cancellation/reorder, payment attempts | Delivered orders now expose a review submission form through the existing API. |
| `/payments/:id/:outcome` | Payment receipt and status | Test-mode and development-simulation labels remain. |
| `/owner` | Business profile, categories, menu/image upload, order transitions, reviews/replies, analytics | Owner review replies use the existing scoped API. |
| `/partner` | Profile, availability, assigned trips, status transitions, consented location sharing | Existing API-backed flows are present. |
| `/admin-dashboard` | Overview, users, restaurants, orders, categories, coupons, commission, activity | Search, filtering and pagination are present. Review moderation API exists but has no dashboard screen. |

## Remaining UI/API gaps

- Public review browsing/rating distribution and admin review moderation screens are not routed.
- Account identity cannot be edited because there is no profile-update endpoint.
- Search suggestions/recent-search management do not have dedicated UI controls.
- Location-specific trending is not available; no customer location ranking is implied.
- Admin coupon UI exposes basic creation and activation; detailed usage limits, restaurant scope, first-order and free-delivery fields are not fully exposed.
- Owner stock can be set on item creation, but editing stock and low-stock alerts are incomplete.
- These are source-level findings. API reachability and backend validation still require a running development stack.

## Design, accessibility and performance

- `frontend/src/styles-brand.css` defines color, typography, component, spacing, focus, reduced-motion, and responsive tokens.
- Route pages remain lazy-loaded in `frontend/src/App.tsx`.
- Cloudinary images use `f_auto`, `q_auto`, and bounded widths through the shared image helper; `FoodImage` handles unavailable assets.
- Responsive CSS includes narrow phone, mobile, tablet and desktop breakpoints. Dashboard tables keep their columns in horizontal scrolling containers.
- Browser visual QA could not run because the browser access host was unavailable and Windows browser URL identification failed. The existing Vite process also prevented launching a second instance under its project lock.

## Follow-up

1. Run against the local development API and exercise auth, customer, owner, partner, and admin flows.
2. Add public-review browsing and admin moderation UI after testing the APIs with development data.
3. Capture 320, 375, 768, 1024, and 1440px browser screenshots in a session with browser access.
