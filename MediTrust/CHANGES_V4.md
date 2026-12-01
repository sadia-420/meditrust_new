# MediTrust v4 — what changed and how to deploy

## Deploy on PythonAnywhere (in this order)
1. **Back up** your current `db.sqlite3` and `.meditrust_secret` (QR signatures depend on that secret).
2. Copy the new files over your project. **Keep your existing** `db.sqlite3` and `.meditrust_secret` (they are not in this zip).
3. Bash console, inside the project, with your virtualenv active:
   ```
   python manage.py migrate            # adds the new "report" table (tracking.0002)
   python manage.py collectstatic --noinput
   ```
4. In the WSGI file (Web tab), before the application line, set:
   ```
   os.environ['MEDITRUST_CONTACT_EMAIL'] = 'your-real-email@example.com'   # shown on Privacy/Terms
   ```
   Do **not** set `DJANGO_DEBUG=1` on the server. If you add a custom domain also set
   `DJANGO_ALLOWED_HOSTS` (comma separated) and `CSRF_TRUSTED_ORIGINS` (`https://yourdomain`).
5. Press **Reload**. Visit `/`, `/report/`, `/privacy/`, and switch language with the বাংলা button.

Local use: `RUN_WINDOWS.bat` now sets `DJANGO_DEBUG=1` for you.

## Changes
**Trust / content**
- Removed the fake "32,000 / 180 / 99.9%" stats and the "Trusted by pharmacies nationwide" claim. The home page now shows real counts from your database and hides the strip while there is nothing to show (so it can never show "0").
- Counter bug fixed: numbers are in the HTML and JS only animates them, so they never stick at 0 (no-JS, reduced motion).
- Demo card is labelled "Example only — not a real pack".
- New "What the result means" section (valid, not found, expired, recalled, already sold, reused code).
- Real Privacy, Terms and FAQ pages; footer links fixed; medical disclaimer in footer.

**Features**
- Public "Report a suspicious medicine" form (`/report/`), spam honeypot, admin review list on the dashboard and in `/admin/`.
- Bangla / English switch (nav + home, scan, report, footer, all verification result messages).
- Partners menu (Manufacturer / Pharmacy / Register) in the header.

**Security**
- `DEBUG` is now OFF by default; `ALLOWED_HOSTS` restricted (was `*`).
- HTTPS redirect, secure cookies, HSTS (30 days), nosniff, referrer policy, frame deny, Permissions-Policy (camera only for your own pages).
- Rate limits: login (per IP and per username lockout), serial/verify lookups, reports, registration (`config/throttle.py`, limits in `settings.py`).
- Minimum password length 10; session lifetime 12 h.
- Fixed `MAILERS` → `EMAIL_BACKEND` setting.

**SEO / accessibility / UX**
- Canonical + Open Graph tags, favicon, `robots.txt`, `sitemap.xml`.
- Serial field: uppercase keyboard, no spellcheck, max length. Bengali font stack and line height.

**Tests**: 48 passing (13 new). One old test checked wording that no longer existed and was updated.

## Still to do (not done here)
Custom domain, 2FA for partners, password reset by email, Content-Security-Policy, PostgreSQL + paid hosting before real traffic,
error monitoring/backups, Lighthouse tuning, real screenshots/demo video, native-speaker review of Bangla text,
legal review of Privacy/Terms, Bangla versions of FAQ/Privacy/Terms and the partner portals.
