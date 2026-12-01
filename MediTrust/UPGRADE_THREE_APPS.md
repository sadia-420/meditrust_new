# Upgrade the existing one-app MediTrust installation

This release registers three functional Django apps: `accounts`, `medicines`
and `tracking`. It has seven model classes and eleven explicit foreign key
fields. Read this guide when updating your existing PythonAnywhere site.

## Existing PythonAnywhere site: Sanjid123

1. Upload the new `PythonProject26.zip` to `/home/Sanjid123` using Files.
   Keep your running project in `/home/Sanjid123/PythonProject26`.
2. Open a Bash console. Extract the update into a separate directory:

   ```bash
   cd /home/Sanjid123
   unzip PythonProject26.zip -d meditrust_three_apps_update
   ```

3. Run the upgrade helper from that separate update directory, using your
   existing virtual environment:

   ```bash
   /home/Sanjid123/PythonProject26/.venv/bin/python /home/Sanjid123/meditrust_three_apps_update/PythonProject26/upgrade_existing.py /home/Sanjid123/PythonProject26
   ```

   The helper first saves a dated backup alongside the existing project. It
   uses SQLite's backup API for a consistent database copy, and backs up the
   existing code, settings and local signing key. The virtual environment and
   collected static assets are reproducible and excluded from the backup.

   It installs the new source while retaining your existing database, signing
   key, virtual environment and hosting settings. It changes `INSTALLED_APPS`
   to the three application configs, and supplies `STATIC_ROOT` only if it was
   missing. It removes the obsolete one-app source files. It never resets
   passwords or runs the demo seeder.

4. Apply the supplied migrations and refresh collected assets:

   ```bash
   cd /home/Sanjid123/PythonProject26
   source .venv/bin/activate
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py check
   python manage.py project_structure
   ```

   The final line should report:

   ```text
   Total: 3 custom apps, 7 model classes, 11 foreign key fields.
   ```

5. On PythonAnywhere's Web tab, retain the existing source-code path, virtual
   environment and WSGI configuration. Confirm the static mapping is:

   | URL | Directory |
   | --- | --- |
   | `/static/` | `/home/Sanjid123/PythonProject26/staticfiles` |

   Click Reload, then press Ctrl+F5 on your site. Check login, stock, sales and
   one of your existing signed QR links. Keep the dated backup until the
   updated site has been checked.

Do not extract the full release directly over the running project: the ZIP
contains a starter database. The separate extraction and helper above retain
your newer site records. Do not delete your database or run `migrate --fake`.

## Existing local project on Windows

Extract the new ZIP into a separate update folder. Run its helper with your
existing project's virtual environment, supplying the existing project path:

```powershell
& 'C:\path\to\existing\PythonProject26\.venv\Scripts\python.exe' 'C:\path\to\update\PythonProject26\upgrade_existing.py' 'C:\path\to\existing\PythonProject26'
```

Then, in the existing project's terminal:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py project_structure
```

## How existing records are preserved

- The application modules have changed; the seven existing `core_*` database
  tables and their primary keys are retained. The supplied state migrations
  adopt those tables under the new model owners rather than dropping them.
- `accounts` deliberately retains Django's historical `core` app label. This
  keeps `AUTH_USER_MODEL = 'core.User'`, applied migration history and the
  existing `/admin/core/user/` URL valid. `accounts` is the registered app;
  the small `core` directory contains only historical import shims.
- Content types move with the six moved models. Permission assignments and
  admin history are retained, including a merge for content types left by a
  partial migration. New admin model URLs use `/admin/medicines/` and
  `/admin/tracking/`.
- Medicine identities, signatures, stock and sale records stay unchanged.
  Existing QR links keep working when the site's address and signing key
  are retained. This app split alone does not require reprinting labels.

## New installation

Use README.md's normal startup steps in a fresh folder. The retained
historical migrations also work with an empty database, followed by the
three-app adoption migrations.
