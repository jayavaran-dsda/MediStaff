# Deploy MediStaff on PythonAnywhere Free

This guide prepares a standard `YOUR_USERNAME.pythonanywhere.com` deployment. Replace `YOUR_USERNAME` everywhere with your actual account name. The project has not been deployed to your account; no live deployment is claimed.

## Current free-account constraints

Official documentation checked on 2 December 2026 lists one web app, one web worker, 512 MiB disk space, two consoles and a one-month web-app expiry. New free accounts do not include MySQL: the cutoff is 15 January 2026 in the US system or 8 January 2026 in the EU system. SQLite is available to everyone. Older eligible accounts can optionally use MySQL.

Sources: [Free account features](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/), [database availability](https://help.pythonanywhere.com/pages/KindsOfDatabases/), [free-account changes](https://blog.pythonanywhere.com/221/).

MediStaff therefore defaults to SQLite and uses WSGI, local static assets and browser-side animation. No background task, npm build, WebSocket, paid service or outbound runtime download is needed. SQLite is suitable for this small academic demonstration; PythonAnywhere does not recommend it as a general high-traffic production database.

## 1. Create or select the account

Create a free account at [PythonAnywhere](https://www.pythonanywhere.com/). Note your exact username. If the account already hosts another project, remember the free account has only one web app; do not overwrite that project accidentally. Choose the account intended for MediStaff.

## 2. Upload or clone

**ZIP method:** Open the Files tab, upload `MediStaff.zip` into your home directory, then open a Bash console:

```bash
cd ~
unzip MediStaff.zip
cd ~/MediStaff
ls
```

You should see `manage.py`, `config`, `workforce`, `templates`, `static`, and `requirements.txt`. Avoid nested paths such as `MediStaff/MediStaff/manage.py`.

**Git alternative:** After you have created and pushed your own repository:

```bash
cd ~
git clone https://github.com/YOUR_GITHUB_USERNAME/MediStaff.git
cd ~/MediStaff
```

Use your own repository URL. Do not upload `.venv`, `.env`, local databases or private portraits.

## 3. Create a virtual environment

Use a Python version offered by your account's Web tab and installed in the console. Python 3.12 or 3.13 is recommended. The example below uses 3.12:

```bash
python3.12 --version
python3.12 -m venv ~/.virtualenvs/medistaff
source ~/.virtualenvs/medistaff/bin/activate
python --version
```

If only 3.13 is available, consistently use `python3.13` and select 3.13 when creating the web app.

## 4. Install dependencies

```bash
cd ~/MediStaff
python -m pip install --no-cache-dir -r requirements.txt
```

Do not install `requirements-mysql.txt` for the SQLite deployment. `--no-cache-dir` reduces package-cache disk use. Keep one project virtual environment rather than duplicate environments. Assets total only a few MiB, but dependencies and collected static copies also consume the account quota.

## 5. Create the production environment configuration

```bash
python scripts/configure.py --production --host YOUR_USERNAME.pythonanywhere.com
```

This creates `.env` with a fresh secret key, `DEBUG=False`, the exact hostname, its HTTPS trusted origin, and SQLite. It refuses to overwrite an existing file.

If you need to edit `.env`, open it in the Files tab. Confirm these entries, keeping the generated secret key unchanged:

```dotenv
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=YOUR_USERNAME.pythonanywhere.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://YOUR_USERNAME.pythonanywhere.com
DB_ENGINE=sqlite
DJANGO_TIME_ZONE=Asia/Kolkata
```

The settings load `.env` using an absolute project-root path, so both management commands and WSGI use the same values. Never put the key or database password into GitHub.

## 6. Create the Web application

Open **Web → Add a new web app**. Select your free subdomain, then **Manual configuration**, then the Python version used for the virtual environment. Do not select the wizard that creates a new Django project.

On the Web tab set:

| Field | Value |
|---|---|
| Source code | `/home/YOUR_USERNAME/MediStaff` |
| Working directory | `/home/YOUR_USERNAME/MediStaff` |
| Virtualenv | `/home/YOUR_USERNAME/.virtualenvs/medistaff` |

## 7. Set the WSGI file

Click the **WSGI configuration file** link on the Web tab. This is the `/var/www/..._wsgi.py` file, not the project's `config/wsgi.py`.

Replace the example content with:

```python
import os
import sys

project_path = '/home/YOUR_USERNAME/MediStaff'
if project_path not in sys.path:
    sys.path.insert(0, project_path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Save. A copy is in `docs/pythonanywhere_wsgi.py.example`.

## 8. Apply migrations

In the Bash console, with the virtual environment activated:

```bash
cd ~/MediStaff
python manage.py migrate
```

This creates `db.sqlite3`. Keep it private and out of Git.

## 9. Create the administrator

```bash
python manage.py createsuperuser
```

Choose your own strong password. The terminal intentionally shows no password characters. The superuser can sign in at `/login/` and use the management workspace; `/system-admin/` is the Django administration console.

## 10. Populate fictional data

```bash
python manage.py seed_demo
python manage.py setup_demo_users
```

The second command is optional and prompts privately for passwords for three demo roles. Do not publish unrestricted administrator credentials on a public landing page, README or screenshot. Use these accounts only for supervised evaluation or private access.

To refresh dates later:

```bash
python manage.py seed_demo --refresh
```

This rebuilds records attached to marked DEMO employees only. Read `DATABASE.md` before using it after manual demo edits.

## 11. Collect static files and check production settings

```bash
python manage.py collectstatic --noinput
python manage.py check --deploy
```

The expected check result is no issues. `collectstatic` copies CSS, JS, video, images and Django admin assets into `staticfiles/`. Run it again after changing frontend assets.

## 12. Configure static and private media delivery

Add this mapping under **Web → Static files**:

| URL | Directory |
|---|---|
| `/static/` | `/home/YOUR_USERNAME/MediStaff/staticfiles` |

**Do not add a public `/media/` or `/private-media/` mapping.** Employee portraits are private. MediStaff serves them through authenticated Django routes that check whether the viewer is a manager or the employee concerned. Uploads live in `/home/YOUR_USERNAME/MediStaff/media/`; the directory is created when an image is uploaded. Keep the project folder writable by your account. This deliberately prevents a guessed media URL from bypassing permissions.

## 13. Reload and verify

Click **Reload** on the Web tab. Open:

```text
https://YOUR_USERNAME.pythonanywhere.com/
```

Check the landing page, imagery and video. Sign in with your own administrator credentials. Verify the dashboard, a staff profile, a filtered report and a staff-role account in a separate browser session. Check that the staff account cannot open `/reports/` or another employee's profile.

Use HTTPS. Production cookies and redirects are configured for HTTPS. Do not use `runserver` to host the public app; PythonAnywhere uses WSGI.

## 14. Troubleshoot

| Problem | Check |
|---|---|
| Bad Request / `DisallowedHost` | Add the exact lower-case domain displayed by your Web tab to `DJANGO_ALLOWED_HOSTS`, without `https://`. Reload. |
| CSRF verification failed | Confirm the exact HTTPS origin is in `DJANGO_CSRF_TRUSTED_ORIGINS`; reload, refresh the form and sign in again. |
| `No module named django` | Web tab virtualenv must point to the same environment where requirements were installed. |
| `No module named config` | WSGI `project_path` must be the folder containing `manage.py`. |
| Missing secret key | `.env` must be in that folder and contain a generated key, not the placeholder. |
| Unstyled page / missing media | Run collectstatic; check the `/static/` mapping and reload. For staff portraits, sign in; do not expose the upload folder publicly. |
| MySQL unavailable | Use `DB_ENGINE=sqlite`; new free accounts do not include MySQL. |
| `no such table` | Activate the correct environment, enter the correct project folder and run migrate. |
| SQLite readonly | Check ownership/write access to the project directory and database file. |
| Database locked | Keep writes short; stop overlapping bulk operations. The free single-worker demo is not intended for heavy parallel edits. |
| Error 500 | Read the Web tab error log. Keep DEBUG=False on the public app. |
| Redirect loop | Check HTTPS/proxy configuration; use the standard subdomain and supplied WSGI/settings. |
| Disk quota | Remove unused ZIP uploads, old virtual environments and disposable caches after confirming what they contain. Preserve databases, uploads and needed backups. |

Do not delete databases or reset migrations as a generic troubleshooting step.

## 15. Renew the free web application

Check the **Web** tab's expiry date and use its renewal/extend control before expiry. The current free plan lists a one-month expiry. Follow the date displayed for your account; do not assume the older three-month period. Set your own reminder if useful. An expiring app does not mean its source has been verified or backed up elsewhere.

## Updating later

Back up the database and private uploads. Upload changed source or pull your own GitHub repository, activate the environment, install changed requirements, run migrations, collect static files and reload. Preserve `.env`, `db.sqlite3` and `media/`. If approved future leave dates have elapsed, run `python manage.py sync_leave_attendance` before exporting attendance history.

Official references: [Django deployment](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/), [static files](https://help.pythonanywhere.com/pages/DjangoStaticFiles/), [environment variables](https://help.pythonanywhere.com/pages/environment-variables-for-web-apps/).
