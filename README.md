# MediStaff

**The pulse of hospital workforce management.**

MediStaff is a complete Django 5.2 hospital staff management mini-project with a cinematic public website and a role-protected management workspace. It is intended for academic demonstration with fictional data, not for clinical decisions or patient records.

The experience includes a real healthcare video, an ECG opening sequence, a GSAP scroll-driven platform showcase, an interactive hospital workforce network, locally bundled imagery and fonts, a responsive dashboard, and persistent light/dark themes. No npm build, paid API or CDN is required to run it.

## Start here

1. Extract the ZIP. Open the **MediStaff** folder containing `manage.py` in VS Code.
2. Follow [Windows setup](docs/WINDOWS_SETUP.md) for a local installation. MySQL is the intended local database; SQLite is also available for a quick preview.
3. Follow [PythonAnywhere deployment](docs/PYTHONANYWHERE.md) to publish on a free account using SQLite.
4. Use [Feature guide](docs/FEATURES.md), [architecture and viva notes](docs/ARCHITECTURE_AND_VIVA.md), and [test results](docs/TEST_RESULTS.md) for your evaluation.

## Quick local preview (SQLite)

With Python 3.12 or 3.13 installed, run these from the project folder in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/configure.py
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo
python manage.py setup_demo_users
python manage.py runserver
```

Use `py -3.13` instead if that is the installed version. Open **http://127.0.0.1:8000/**. Sign in with the superuser or one of the privately configured demo users. There are **no built-in passwords**. `setup_demo_users` asks for separate passwords without displaying them; it does not overwrite existing users.

For local MySQL, use `requirements-mysql.txt` and `python scripts/configure.py --mysql` instead. See the Windows guide before creating `.env`.

## What is included

| Area | Working capabilities |
|---|---|
| Staff | Create, view, edit, search, filter, sort, paginate, upload portrait, archive; protected permanent deletion |
| Departments | Cards, employee counts, staff drill-down, administrator CRUD, protected deletion |
| Attendance | Daily statuses, date/department/search filters, check-in/out, overnight times, unique employee-day records |
| Leave | Personal submission, edit/cancel pending requests, manager approval/rejection, overlap and conflict checks, history |
| Scheduling | Morning/evening/night shifts, weekly calendar, daily filter, CRUD, overnight and leave-conflict checks |
| Reporting | Staff, department, attendance, leave and shift reports; active filters, charts, CSV, print |
| Accounts | Session authentication, POST logout, password change, role management, private portraits |
| Workspace | Database KPIs, Chart.js charts, recent activity, quick navigation (`Ctrl/Cmd K`), notifications, fullscreen, mobile sidebar |

## Roles

| Capability | Administrator | HR Manager | Staff Member |
|---|---|---|---|
| Staff records and salary | All | All except administrator-linked edits | Own record; salary hidden |
| Department changes | Yes | View only | No |
| Attendance and shifts | Manage | Manage | Own records only |
| Leave | Manage and review | Manage and review | Submit/edit/cancel own pending requests |
| Reports | Yes | Yes | No |
| User roles/accounts | Yes | No | No |
| Django system admin | Superusers only | No | No |

A manager cannot approve or reject their own leave. Operational Django admin models are read-only so normal workflow checks cannot be skipped through that interface. Superusers retain standard Django user/group administration.

## Demonstration data

`python manage.py seed_demo` creates 10 departments, 60 employees, approximately 30 days of attendance, 35 leave requests and 14 days of shifts using dates relative to the run. Names are fictional, emails use `example.invalid`, and phone numbers are blank. Re-running leaves an existing populated demo unchanged.

`python manage.py seed_demo --refresh` rebuilds operational history **only for marked DEMO employees**. It preserves unrelated employees, departments and account credentials. It does remove manual attendance, leave and schedules attached to those demo employees; do not attach real data to demo employees.

## Tests

```bash
python manage.py check
python manage.py test workforce
python manage.py makemigrations --check --dry-run
```

For a production configuration, also run `python manage.py check --deploy`. This intentionally warns if run with local `DEBUG=True`. The production configuration passed without warnings during delivery QA.

## Project layout

- `config/`: settings, URL routes, WSGI entry point.
- `workforce/`: models, forms, permission helpers, transactional services, views, tests, migrations and management commands.
- `templates/`: public website, authentication and management templates.
- `static/css/`: shared styles, public pages and dashboard styles.
- `static/js/`: core UI, scroll/motion utilities and charts/workspace interactions.
- `static/vendor/`, `static/images/`, `static/videos/`: bundled dependencies and licensed assets.
- `scripts/configure.py`: secure initial environment configuration.
- `docs/`: deployment, local setup, features, architecture, assets and test evidence.

## GitHub

Create an empty repository in your own GitHub account, then run:

```bash
git init
git add .
git status
# Confirm .env, media/, staticfiles/, databases and virtual environments are absent.
git commit -m "Build MediStaff hospital workforce platform"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/MediStaff.git
git push -u origin main
```

A GitHub repository and live PythonAnywhere app have **not** been created by this delivery. The ZIP contains source and deployment configuration; local database files, credentials, test preview snapshots and virtual environments are excluded.

## Credits

See [asset attribution](docs/ASSETS.md). Stock-photo subjects are illustrative and do not endorse MediStaff. Third-party library licenses remain in `static/vendor/licenses/`.
