# Run MediStaff on Windows

## 1. Prepare the folder

Install Python 3.12 or 3.13, VS Code, and MySQL 8.0.11+ (8.4 is suitable). Extract `MediStaff.zip` into a simple path such as `C:\Projects\MediStaff`. The correct folder contains `manage.py`.

Open that folder in VS Code, then Terminal → New Terminal:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
```

If using Python 3.13, replace `py -3.12` with `py -3.13`. If PowerShell blocks activation, use Command Prompt and `.venv\Scripts\activate.bat`, or call `.\.venv\Scripts\python.exe` in place of `python`. Changing system-wide execution policy is not required.

## 2. Choose the database

### Recommended local development: MySQL

In MySQL Workbench, connect using your local administrator account. Replace the sample password before running:

```sql
CREATE DATABASE medistaff CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'medistaff'@'localhost' IDENTIFIED BY 'CHOOSE_A_UNIQUE_LOCAL_PASSWORD';
GRANT ALL PRIVILEGES ON medistaff.* TO 'medistaff'@'localhost';
```

Back in the VS Code terminal:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements-mysql.txt
python scripts/configure.py --mysql
```

Enter the database name and user `medistaff`, your chosen database password, host `127.0.0.1`, and port `3306`. The script writes a private `.env`; it never prints your password or generated Django key. If mysqlclient cannot install, check that your Python version has a supported Windows wheel. Use Python 3.12/3.13; a source build may require Visual C++ and MariaDB Connector/C. SQLite is available while resolving the driver setup.

### Fast alternative: SQLite

```powershell
python -m pip install -r requirements.txt
python scripts/configure.py
```

Do not run both configure commands: the script intentionally refuses to overwrite an existing `.env`. To change databases later, edit `.env` using `.env.example` and the database guide.

## 3. Create database tables and users

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo
python manage.py setup_demo_users
```

The first command applies committed migrations. The second asks for a username, email and password. Password entry is hidden: typing without seeing characters is normal.

The final command creates `demo_admin`, `demo_hr` and `demo_staff` with passwords **you choose**. They are optional private demonstration accounts. The staff account is linked to `DEMO-001`. Existing usernames/passwords are never replaced.

## 4. Start the website

```powershell
python manage.py check
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`. Use **Enter workspace** to sign in. Leave the terminal running; Ctrl+C stops the server. The landing page works without signing in; management pages require an account.

After changing Python files, the development server normally reloads automatically. After changing CSS or JS, refresh the browser with Ctrl+F5. Do not open template HTML files directly: Django must render them.

## 5. Try the three roles

- Administrator: create a department, add an employee, inspect reports, create a linked account.
- HR: manage employees, attendance, shifts and leave; department changes and account administration are denied.
- Staff: view only their own data, edit contact details and request leave.

Use separate private browser windows to test each user without session confusion. Leave approval may be refused if a scheduled shift overlaps; remove or reassign the conflicting shift first.

## 6. Verification

```powershell
python manage.py test workforce
python manage.py makemigrations --check --dry-run
```

MySQL tests create a temporary test database and may require a separate test database permission. Use an isolated local test user; do not grant broad privileges to a production database user. The delivered test suite was executed using SQLite.

## Common issues

| Message | Fix |
|---|---|
| `No module named django` | Activate the virtual environment and install requirements using its Python. |
| `Set a unique DJANGO_SECRET_KEY` | Run `python scripts/configure.py` once, or replace the placeholder in `.env`. |
| `.env already exists` | It is preserved intentionally. Edit it; do not delete a working secret key casually. |
| MySQL access denied | Check DB_USER/DB_PASSWORD, MySQL user host and grants. |
| `No module named MySQLdb` | Install `requirements-mysql.txt`. |
| Port already in use | Run `python manage.py runserver 8001`, then open port 8001. |
| Login loops on localhost | Local `.env` must use `DJANGO_DEBUG=True`; production cookies require HTTPS. |
| No employees | Run `seed_demo`, or create staff through an administrator account. |
| Staff login has no employee | Create/link it using the account administration form; demo setup links `demo_staff`. |

The fonts, video, imagery and JavaScript libraries are local assets. Internet access is needed for installation, not normal application usage.
