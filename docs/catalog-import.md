# Manual restaurant catalog import

`import_restaurant_catalog` copies the fictional kitchens and menus from the existing catalog into the configured Django database. It does **not** call `seed_demo`, create accounts, or create orders, reviews, payments or delivery activity. It is never run automatically during startup or deployment.

## Owner prerequisite

Designate an existing account that is active, has role `restaurant_owner`, and is neither staff nor a superuser. The known development seed owner is rejected. A normal user can register and be assigned the restaurant owner role by an authorized administrator; the importer does not set or reset that user's password. Confirm that the account belongs to the intended owner before running the command.

## Commands

Use the production environment's normal `DATABASE_URL` and Django settings. Replace `owner@example.com` with the designated account's email. Check the target database connection before running a write command.

```sh
python manage.py import_restaurant_catalog --owner-email=owner@example.com --dry-run
python manage.py import_restaurant_catalog --owner-email=owner@example.com
```

Alternatively, set `FOODRUSH_CATALOG_OWNER_EMAIL` in the private host environment and omit `--owner-email`. An owner must be designated either way. The command accepts `DEBUG=False` and uses Django's configured database, including PostgreSQL. No Neon connection is made by the command itself except when an operator explicitly executes it with a Neon `DATABASE_URL`.

New restaurants start `is_published=False`, `is_open=False` and with a zero rating because no customer reviews are fabricated. Review the fictional names, addresses, prices and images before an administrator publishes a listing and its owner opens it. Existing matching slugs owned by the designated owner are left completely unchanged; a slug assigned to another or ownerless account aborts the entire import. Every write runs in a single transaction.
