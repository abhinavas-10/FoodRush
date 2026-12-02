# FoodRush image verification — 2026-12-01

## Audit and delivered assets

Before: 10 restaurants, 120 dishes, no empty/missing local references, 117 generic SVG references, and 13 remote references with undocumented licensing. Remote URL failures and the initial incorrect-image count were not established. `before.json` preserves this inventory.

After: all 130 records point to relevant local images. The 120 dish assignments are distinct; ten cuisine covers intentionally reuse suitable dish images. `current.json` lists every ID/name/reference, availability, dimensions, decode and HTTP evidence. `unresolved.json` has no missing/placeholder/source issues; browser verification remains separate and incomplete.

106 new original AI-generated food images were produced using the built-in image tool; 14 existing generated assets were reused. 212 new JPEGs provide 720px images and 240px previews. Prompts and original generation paths are in `scripts/generated-food-assets.json`. These are illustrative food assets for fictional restaurants, not photographs of actual venues. No third-party reference artwork was copied or stock images hotlinked.

All 120 images were decoded and visually reviewed in ten contact sheets. Mushroom melt, vegetable stew and puttu were regenerated to correct visible mismatches and individually reviewed. Three refinement prompts are in `scripts/food-asset-refinements.json`. Final contact sheets were regenerated. Visual correspondence is not certification of ingredients or regional authenticity. Contact sheets are not website screenshots.

## Source and database changes

`FoodImage` maps exact legacy demo references while preserving custom uploads. Full-image swaps wait for decoding; preview and full failures are separate; changed sources reset applicable state and stale effect callbacks are ignored. Restaurant cards/detail pages use exact slug mappings. The selected dinner-table plate uses 720px while other plates use 240px previews. Existing interactions and server prices remain intact.

The seed command uses the new mapping for future fresh databases. The Django backfill supports dry runs, disposable database guards and transactional image-only updates. Python was unavailable, so the guarded Node SQLite fallback was executed: 130 proposed changes, exactly 130 image fields updated, then zero changes on repeat dry run. It required the exact demo database path, disposable marker and DEMO addresses. A hash of all table data excluding these image fields matched before/after. No records were created/deleted and no other data changed. Evidence: `backfill-result.json`.

## Executed results

| Check | Actual result |
| --- | --- |
| `npm.cmd run check` | PASS |
| `npm.cmd run build` | PASS; 6.86 seconds, 1654 modules |
| `node --test scripts/image-manifest.test.cjs` | PASS; 3 tests |
| Read-only database audit | 10 restaurants, 120 dishes, zero missing local images |
| HTTP image checks | 240/240 HTTP 200 JPEG responses |
| API | 10 restaurants, 110 available dishes; ten stored dishes intentionally unavailable |
| Backfill idempotency | Zero changes on repeat dry run |
| Django check | BLOCKED: `python : The term 'python' is not recognized as the name of a cmdlet, function, script file, or operable program.` |
| Django regression tests | NOT RUN; Python unavailable |
| Browser checks | BLOCKED; browser access host unavailable |

All full images/previews also exist in production output. Four Django tests cover exact/empty seed mappings, custom-image preservation, idempotency and non-development rejection; run them locally. React image lifecycle behavior was reviewed in source but not exercised in browser automation.

## Performance and limitations

Measured total full-image payload: 15,777,480 bytes; previews: 2,109,570 bytes. Largest full image: 176,874 bytes; largest preview: 22,093 bytes. These are file/HTTP measurements, not page-load benchmarks. The page does not load the whole catalog at once.

JPEG uses the available Windows encoder; no WebP/AVIF dependency was added. Top-down presentation varies for burgers and drinks. Images may soften beyond 720px. Browser cache behavior, five-second stability, mobile layouts, CLS, Lighthouse and throttled-network performance remain unverified. No page screenshots were captured. The requested two browser refinement passes remain pending; asset contact-sheet review and three corrected images were completed.

## Windows CMD preview and verification

Frontend, in a separate terminal:

```bat
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush\frontend
set "VITE_API_BASE_URL=http://127.0.0.1:8001/api/v1"
npm run dev -- --port 5174 --strictPort
```

Use the existing working Python environment, not broken `.venv_old`. No seed/reset is needed; the images are already backfilled:

```bat
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush\backend
python manage.py check --settings=config.demo_settings
python manage.py test apps.restaurants.test_demo_images --settings=config.demo_settings
python manage.py backfill_demo_images --settings=config.demo_settings --dry-run
python manage.py runserver 127.0.0.1:8001 --settings=config.demo_settings
```

With both servers running, use Node with `node:sqlite` support:

```bat
cd /d C:\Users\Lenovo\OneDrive\Desktop\FoodRush
node scripts/audit-images.cjs
node scripts/backfill-demo-images.cjs --dry-run
node scripts/verify-image-http.cjs
cd frontend
npm run check
npm run build
cd ..
node --test scripts/image-manifest.test.cjs
```

Manual checks at 390x844, 768x1024, 1440x900 and 1600x900: hard refresh, wait five seconds, rotate by buttons/keyboard/drag/touch, switch restaurants, open menu chapters, inspect meal builder and detail pages. Check correct food/prices, stable images, distortion/overflow and focus. Block full-image loading with a cached preview to test fallback. Repeat with reduced motion and a slow network. Do not record these as passed until performed.

`files-changed.txt` lists individual source, report and asset paths. Unrelated existing Git changes were preserved. No commit, push or deployment occurred.
