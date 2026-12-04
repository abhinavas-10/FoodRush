# FoodRush interview guide

## Thirty seconds

FoodRush is a four-role food delivery portfolio app. A customer builds a customized meal, the restaurant prepares it, a partner delivers it, and the customer can track and review it. React renders the storefront. Django owns prices, permissions, stock and order transitions. Checkout creates a demo order without collecting money.

## Two minutes

Start on a restaurant's menu and select a larger serving. The browser shows an estimate, but sends item and option IDs to Django. Django validates the choices and recalculates the cart. At checkout it locks the cart and inventory, checks the restaurant and coupon, creates order lines with price snapshots, and clears the cart in one transaction. The snapshot explains why a later menu edit cannot silently reprice a completed order.

Next switch to the owner dashboard. Its order actions depend on both restaurant ownership and current status. A ready order can be assigned to a delivery partner, who accepts it and records pickup, dispatch and delivery. Django stores the transitions and publishes an event after commit. The React tracking page can refetch order detail when an event arrives, and recover after a disconnect. An admin can review platform activity without becoming the owner of every restaurant. Explain the deployment boundary: Vercel serves the compiled site, Render runs Daphne and Django, Neon stores relational data, and Redis carries Channels messages. End with the tested and untested boundaries in [the QA report](QA_REPORT.md).

## Architecture and core data model

```mermaid
flowchart LR
  B[Browser on Vercel storefront] -->|HTTPS REST| D[Render Daphne and Django REST Framework]
  B <-->|WSS| C[Django Channels consumer]
  D --> N[(Neon PostgreSQL)]
  D -->|after transaction commit| R[(Upstash Redis)]
  R --> C
  C -->|order authorization| N
  D -->|optional uploads| I[Cloudinary]
```

```mermaid
erDiagram
  User ||--o{ Restaurant : owns
  Restaurant ||--o{ MenuCategory : groups
  MenuCategory ||--o{ MenuItem : contains
  MenuItem ||--o{ MenuOptionGroup : offers
  MenuOptionGroup ||--o{ MenuOption : contains
  User ||--o| Cart : maintains
  Cart ||--o{ CartLine : contains
  MenuItem ||--o{ CartLine : selected
  User ||--o{ Order : places
  Restaurant ||--o{ Order : prepares
  Order ||--o{ OrderLine : snapshots
  Order ||--o{ OrderStatusHistory : records
  User ||--o| DeliveryPartnerProfile : operates
  Order ||--o| DeliveryAssignment : assigned
  DeliveryAssignment ||--o{ DeliveryAssignmentHistory : records
  Order ||--o| Review : receives
  Review ||--o{ ReviewReport : flags
  Order ||--o{ PaymentTransaction : tracks
  Coupon ||--o{ CouponRedemption : applied
  User ||--o{ Notification : receives
```

The ER diagram emphasizes the order journey. User preferences, saved addresses, viewed items, favorites, notification preferences, search activity, payment webhook events, platform settings, and admin activity also have Django models.

## Interview questions and answers

1. **What does the product demonstrate?** A customized order moves between four independently authorized workspaces.
2. **Which code decides the landing page after login?** AuthPage reads the authenticated role and redirects to the owner, partner, admin or customer route.
3. **How does public signup work?** RegistrationSerializer explicitly creates a customer.
4. **Who grants an operator role?** An authorized administrator manages roles. Knowing a dashboard URL grants no permission.
5. **Where does authentication live?** Django verifies credentials and Simple JWT issues access and refresh tokens.
6. **Where are tokens held in the browser?** Session storage keeps them across reloads within that browser session. Script access makes XSS prevention important.
7. **What happens on expiry?** The API client attempts a refresh and coordinates concurrent requests through one refresh operation.
8. **How does logout affect live tracking?** An auth change closes the socket, and logout revokes the refresh token.
9. **Why split category, item and option?** A category controls menu organization while each dish has its own price and allowable choices.
10. **What makes customization valid?** Options must belong to the dish, be available and meet group selection limits.
11. **How is a large serving priced?** The server adds the selected option's price delta to the effective dish price.
12. **What happens if the customer changes a price in the browser?** The backend obtains prices from stored menu and option records.
13. **How are rupees represented?** Django DecimalFields preserve fixed decimal precision.
14. **Which price is effective?** A lower valid discount price takes precedence over the regular price.
15. **How does cart persistence work?** The authenticated user's cart and lines are database records.
16. **Why copy prices into order lines?** Receipts retain the accepted item name, unit price and chosen options after menu edits.
17. **Which checkout steps must agree?** Stock changes, order creation, coupon redemption and cart clearing share a transaction.
18. **Why aggregate quantities across lines?** Different customizations of one dish still consume the same inventory.
19. **Why lock inventory in key order?** Consistent acquisition order reduces contention risks across multi-item checkouts.
20. **What does SQLite testing miss?** It cannot certify PostgreSQL row-lock behavior under competing checkouts.
21. **When is a coupon authoritative?** Checkout validates it again. A preview is an estimate.
22. **Who determines delivery fees?** Restaurant configuration supplies the fee used in the server-side order calculation.
23. **Which order can a customer cancel?** The cancellation endpoint checks customer ownership, payment method and placed status.
24. **How does restaurant preparation progress?** The owner accepts, starts preparation, and marks the order ready for pickup.
25. **Why separate assignment and order state?** A partner can accept or decline an assignment while the order has its own fulfillment history.
26. **How do you scope partner actions?** The backend checks the assigned partner and permitted transition.
27. **What does delivery completion record?** Delivery state and history drive tracking and partner earnings summaries.
28. **Who can submit a review?** The customer of a delivered order. Duplicate reviews for that order are rejected.
29. **Who can reply?** The matching restaurant owner or a permitted administrator.
30. **How does moderation affect ratings?** Publishing or hiding a review recalculates the restaurant average over visible reviews.
31. **Which customer routes use REST?** Discovery, menu detail, favorites, addresses, cart, checkout and order history all use JSON endpoints under /api/v1/.
32. **Why keep realtime alongside REST?** Events signal changes while authorized order detail supplies the current state after reconnect.
33. **How is the WebSocket authenticated?** The first client frame carries an access token. The consumer then authorizes order subscriptions.
34. **Why publish after commit?** A rolled-back transition must not appear as a completed status change.
35. **What does Redis do?** The Channels layer distributes group messages across application processes.
36. **What happens without Redis locally?** The isolated demo uses an in-memory layer suitable for one process.
37. **What does the readiness endpoint prove?** Django can execute a database query at that moment.
38. **Which data lives on Neon?** Users, menus, prices, carts, orders, assignments and other relational records in production.
39. **Why use Daphne?** ASGI supports HTTP and WebSocket traffic in the backend service.
40. **How does Vite find the backend?** VITE_API_BASE_URL is embedded during the frontend build.
41. **Why configure a Vercel rewrite?** React Router must receive the app shell on direct visits to nested routes.
42. **Where are food images hosted?** The fictional catalog uses frontend image assets and previews. Optional owner uploads use Cloudinary.
43. **How does search handle typos?** Search combines database matches with optional RapidFuzz ranking and bounded candidate sets.
44. **How does PostgreSQL search differ locally?** PostgreSQL can rank full-text matches. SQLite uses a different matching path.
45. **What went wrong in dietary search?** Substring matching saw “veg” inside “non-vegetarian”. Parsing the entire diet term preserves its meaning.
46. **How does personalization start with no history?** Available dishes and observed popularity provide candidates before customer preferences or orders accumulate.
47. **What visibility defect did testing find?** Favorites could still return saved names after unpublishing. Shared visibility filters now recheck the parent listing.
48. **How is buyer information isolated?** Customer order detail queries include the authenticated customer, and notification queries include the recipient.
49. **How does image size affect the homepage?** Small previews serve secondary plates, while a larger image is available for the selected dish.
50. **Which work is lazy loaded?** Auth, restaurant detail, orders and role dashboards have separate route chunks.
51. **What payment behavior can you demonstrate?** Demo checkout, server-side totals and order creation. Online Payment shows Coming Soon and payment writes are disabled.
52. **How is the production catalog populated?** A designated existing owner receives new unpublished listings from a transactional importer with dry run and slug conflict checks.
53. **What can an owner export?** Date-filtered analytics as CSV, subject to owner scoping.
54. **What evidence would you bring to an interview?** A browser order journey, the two regression tests, desktop/mobile captures and a separate live readiness check.
55. **Which claims should you avoid?** Business uplift, production throughput, live payment processing and cross-worker Redis reliability lack evidence in this audit.

## Resume description

Built a React and Django food delivery portfolio with four role-based dashboards, transactional checkout, customizable menus, PostgreSQL-backed ordering and authenticated WebSocket tracking. Tested the demo lifecycle and added regressions for catalog visibility and dietary search.
