# MediTrust QA report

## Three-app refactor - 25 October 2026

The registered custom apps are `accounts` (1 model), `medicines` (3 models) and `tracking` (3 models). There are 11 explicit foreign key fields in total. Each domain app owns its forms, views, URL patterns, administration and migrations. The `core` package supplies historical imports only; `accounts` keeps its legacy `core` label to retain the deployed user identity.

Current verification:

- `python manage.py test`: 35 tests passed, including the existing 32 workflow tests, an architecture requirement check and two database-upgrade tests.
- Migration checks cover unchanged domain rows, password hashes, signed QR identities, ownership, sales, verification history, authenticated sessions, direct/group permissions, admin history and partial-migration content-type merging.
- An existing database copy upgraded with all row counts retained and all 17 test strip signatures still valid.
- `python manage.py makemigrations --check --dry-run`: no changes detected.
- `python manage.py check`: no issues.
- All 19 browser scenarios passed: homepage/navigation, simulated live camera and QR image decoding, scanner error recovery, manufacturer/pharmacy flows, transfers/receipt/sales, mobile layout, reuse warnings, and the Accounts/Medicines/Tracking admin groups with all seven model pages.
- The upgrade helper was exercised against an existing hosted-style installation. It retained every domain row, password hash, signing key and existing deployment value; migrations, static collection, structure checks and SQLite foreign-key checks passed.

The earlier release checks below are retained as history. Use UPGRADE_THREE_APPS.md for this release; the old five-file scanner update does not install the new application layout.

## QR image button update - 20 October 2026

An explicit **Scan image** action now sits directly below the file picker, before the preview. Selecting a file enables it and shows the filename and preview; decoding starts only when clicked. Failure keeps the selection and offers a retry. Versioned local JavaScript and CSS URLs avoid stale scanner assets.

Verification for this update: all 32 backend tests and the updated 18-scenario browser suite passed. The suite includes file selection without automatic navigation, real QR image decoding after clicking the button, unreadable-image recovery, versioned asset loading, live simulated camera scanning and the full manufacturer/pharmacy workflow. Two final checks confirmed the button placement, image decoding and absence of horizontal page overflow at 1365- and 390-pixel widths.

For an existing installation, follow the five-file update in README.md; no new migration is required and existing application data should be retained.

Checked 20 October 2026 against the integrated partner frontend and Django application.

## Automated backend verification

- `python manage.py test core`: 32 tests passed.
- `python manage.py check`: no system-check issues.
- `python manage.py makemigrations --check --dry-run`: no model/migration drift.
- Existing uploaded SQLite database migrated successfully in an isolated copy. The original database is retained in the release and will migrate on first start. A fresh extraction of the actual release ZIP also passed migration, demo setup, all core page/role checks and verification of all 15 original strip signatures.

Coverage includes role-specific login and access control, safe login redirects, account approval, real QR PNG generation and configurable origins, signed and unsigned links, changed URL signatures, altered stored medicine/expiry metadata, repeated checks from one browser, reuse across browsers, operational-scan exemptions, recall permissions and required reasons, recalled/expired sale and receipt blocking, sale quantities/ownership/history, real transfers and receipt, serial fallback, batch validation and CSRF protection.

## Browser verification

15 end-to-end browser checks passed in Chromium:

1. Partner homepage, logo navigation and desktop layout.
2. Camera starts, stops and restarts through real browser media APIs with a simulated camera.
3. Actual QR-image decoding opens the signed medicine record.
4. Printed serial lookup uses the database and explains its signature limit.
5. Incorrect-role login is rejected in the selected portal.
6. Manufacturer login and dashboard use real stock.
7. Real QR-sheet PNGs and mobile-origin configuration.
8. Manufacturer transfer creates the assigned delivery.
9. Pharmacy login, signed carton receipt, stock sale and sale history work end to end.
10. Carton QR-image decoding preserves the correct receive route and signature.
11. Homepage, scanner, role login and verification fit a 390-pixel phone viewport without horizontal page overflow.
12. A new public browser sees the code-reuse warning.
13. Denied camera permission produces a clear message and leaves retry available.
14. A QR is successfully decoded from a simulated live video-camera feed.
15. No uncaught browser JavaScript errors in these flows.

Three additional final browser checks passed and verify that the served carton QR is visibly rendered with actual code pixels, the internal stock record has accurate wording, and insecure-context camera restrictions leave image upload available. Screenshots of the homepage, scanner, manufacturer dashboard, QR sheet and verification were reviewed at desktop and mobile sizes.

## Practical limits

- A physical phone camera was not available. Camera permissions, focus and network reachability must also be checked on your own device.
- Browsers require HTTPS or localhost for live camera access. Same-Wi-Fi HTTP still supports native-camera link opening, QR-image upload and printed-serial entry. The README includes setup instructions.
- Cross-browser reuse is a signal for possible sharing or copying, not proof of a counterfeit. A copy scanned first can still be the first check. The application does not claim to authenticate physical medicine contents.
- The Windows launcher was inspected; it could not be executed in this Linux test environment. The underlying Django setup, migration and run commands were exercised.
- This report concerns the requested fixes and integrated visible workflows. It is not a claim that every possible browser, deployment, device or future concurrency scenario is defect-free.
