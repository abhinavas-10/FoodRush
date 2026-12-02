# Phase 3 implementation plan

## Preserve and verify current phases
- Keep the existing discovery/auth/cart/order routes and records.
- Run dependency installation, `manage.py check`, migration drift check, Django tests, TypeScript check, and Vite build. In this workspace, registry access currently fails with socket/network permission errors, so runtime verification is reported as blocked rather than passed.

## Backend slices
1. Extend restaurant and menu records additively for hours, open/suspended state, discount pricing and safe image URLs.
2. Add partner profiles, delivery assignments, order status history and platform commission settings.
3. Add owner-scoped restaurant/category/menu/order endpoints; partner-scoped delivery endpoints; admin dashboards, moderation, users, settings and analytics.
4. Centralize order transitions inside `transaction.atomic`, enforce role and ownership checks, and derive all totals/analytics from ORM queries.
5. Add validated Cloudinary upload support behind environment settings; never embed credentials. Keep local image URL behavior when Cloudinary is not configured.
6. Add backend permission, lifecycle, analytics and upload-validation tests.

## Frontend slices
1. Add role-based route guards and a reusable responsive dashboard shell with accessible navigation and error/loading/empty states.
2. Connect owner, delivery partner and administrator dashboards to their APIs.
3. Add responsive Cloudinary URL transformations and intrinsic image sizing on restaurant/menu imagery.
4. Add TypeScript checks/build scripts and document role setup and local development seeding.

## Safety boundaries
- Preserve old `owner` and `partner` role values while supporting the requested canonical `restaurant_owner` and `delivery_partner` values.
- Migrations are additive; do not delete or rewrite existing business records.
- COD remains a simulation. No gateway, production data, secret, deployment, commit, or push is touched.
