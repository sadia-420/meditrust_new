# MediTrust v5

## New
1. **Forgot password by email**: "Forgot your password?" on the login page, emailed link, 2-hour expiry, rate limited.
   Emails are printed in the terminal until you add a real mailbox (see below).
2. **Medicine information after a scan**: uses, dosage, side effects, precautions, composition.
   Shown only for packs that verify and are safe to use (hidden for recalled, expired, tampered).
   Manufacturers must now fill in uses, dosage and side effects when adding a medicine.
   This text is signed into each QR, so it cannot be edited after a batch exists.
3. **Phone + desktop layout**: one-row header with menu button, Scan shortcut, tables turn into cards on phones,
   bigger tap targets, safe areas for iPhone, friendlier file picker.
4. **Admin panel** (log in as admin, then "Admin panel"): Overview, Organisations (approve / reject / block / unblock,
   email on approval), Reports (mark reviewed, recall the batch), Batches (search, recall), Alerts (filter).
   Every admin action is recorded in the Django admin history.
5. Registration now refuses an email that is already used (needed for password reset).

## Real email (optional, do this after the update works)
Add two lines to the WSGI file on PythonAnywhere:
    os.environ['MEDITRUST_EMAIL_USER'] = 'yourgmail@gmail.com'
    os.environ['MEDITRUST_EMAIL_PASSWORD'] = 'your 16-letter Google app password'
Create the app password at myaccount.google.com -> Security -> 2-Step Verification -> App passwords.
Without these, no real emails are sent.

## Update the live site
    cd ~ && unzip -o meditrust_v5.zip -d temp_v5 && cp -r temp_v5/MediTrust/. ~/MediTrust/ && rm -rf temp_v5 meditrust_v5.zip
    workon meditrust-env && cd ~/MediTrust
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py collectstatic --noinput
Then press Reload on the Web tab.

73 automated tests pass.
