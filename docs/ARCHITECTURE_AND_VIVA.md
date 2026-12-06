# Architecture and viva notes

## 60-second project explanation

“MediStaff is a hospital staff management system built using Django 5.2, HTML, CSS, JavaScript and Bootstrap. It connects staff profiles, departments, attendance, leave, schedules and workforce reports. Administrators manage the whole system, HR managers handle operational work, and employees can access only their own information. The public website uses healthcare imagery, video and GSAP animations, while the authenticated dashboard uses actual database data and Chart.js. The database can be MySQL locally and SQLite on PythonAnywhere's free plan. Backend validation prevents duplicate attendance, overlapping shifts and leave conflicts.”

## Request flow

A browser request reaches the WSGI application, then Django middleware, URL routing and the selected view. Authentication identifies the user. Permission helpers and scoped querysets determine which records the user may access. A ModelForm validates submitted data. The view and transactional services apply model-level rules, write through the ORM, and render a template or redirect after a successful POST.

Static assets are served independently on PythonAnywhere. Private employee portraits deliberately stay behind authenticated Django routes.

```mermaid
flowchart TD
    Browser[Browser] --> WSGI[WSGI and middleware]
    WSGI --> Views[Views and permissions]
    Views --> Forms[Forms and services]
    Forms --> Models[Models and ORM]
    Models --> DB[(MySQL or SQLite)]
    Views --> Templates[Django templates]
    Templates --> Browser
```

## Relational design

```mermaid
erDiagram
    USER ||--o| STAFF : linked_profile
    DEPARTMENT ||--o{ STAFF : contains
    STAFF ||--o{ ATTENDANCE : records
    STAFF ||--o{ LEAVE : requests
    STAFF ||--o{ SCHEDULE : assigned
    USER o|--o{ LEAVE : reviews
    USER o|--o{ ACTIVITY : performs
```

A staff member can exist without a login. A management user can exist without an employee profile. The one-to-one link prevents one user from accidentally owning several employee identities.

## Common viva questions

**Why Django?** It provides authentication, sessions, forms, templates, ORM migrations and CSRF protection in one integrated framework. This reduces custom security code and fits a Python-focused mini-project.

**What is the difference between authentication and authorization?** Authentication establishes who signed in. Authorization determines which records and actions that user can access. This project uses Django authentication plus role checks and owner-filtered querysets.

**Are permissions only hidden buttons?** No. Views enforce permissions before queries and writes. Staff queries are filtered by the logged-in user's linked staff record, so changing a URL cannot reveal another employee's records.

**Why three roles?** They reflect distinct responsibilities: administrator access and organisation setup, HR operational management, and employee self-service. A superuser is a privileged Django account and is treated as an administrator.

**Why MySQL locally and SQLite on deployment?** MySQL is the intended local development backend. New PythonAnywhere free accounts lack MySQL access, so the deployment uses SQLite. Django ORM abstracts most database operations. Actual MySQL integration was not exercised in the delivery environment.

**What prevents duplicate attendance?** A database UniqueConstraint on `(staff, date)`, with ModelForm/model validation providing user-friendly feedback first.

**How are overnight shifts handled?** End time earlier than start time means the next day. Validation compares complete timezone-aware intervals and checks neighbouring dates. A shift ending exactly when another starts is allowed.

**How is leave kept consistent with attendance?** Approved leave blocks present/late/absent marking for that date. Approval refuses conflicting presence or shifts and writes elapsed leave attendance transactionally. A maintenance command fills later elapsed dates; the dashboard also reads approved leave ranges directly.

**Does no attendance record mean absent?** No. Unrecorded is a separate state. The dashboard shows present, recorded absence, approved leave and unrecorded coverage separately.

**What is a transaction?** A group of writes that either completes together or rolls back. Leave approval, reviewer metadata and elapsed attendance updates are performed together so partial updates do not survive an error.

**Why archive staff?** Attendance, leave and schedules are historical records. Archiving preserves them; permanent deletion is allowed only under controlled conditions and is blocked by protected relationships.

**What prevents SQL injection and XSS?** Queries use Django ORM rather than interpolated SQL. Django templates escape user values. Forms validate input and CSRF tokens protect state-changing requests. These controls reduce specific risks; they are not a claim of a completed security audit.

**Why escape CSV formulas?** Spreadsheet software can treat cells beginning with `=`, `+`, `-`, `@` or certain control characters as formulas. Exports prefix risky values with an apostrophe so user-controlled text stays text.

**How are uploads protected?** Only validated JPEG/PNG/WebP images up to 2 MiB and 16 megapixels are accepted. Storage filenames are random. Portrait responses are authenticated and do not use a public media mapping.

**How do animations work without burdening the server?** GSAP, CSS, SVG and Canvas run in the browser. The server renders HTML/data. Reduced-motion and low-performance checks simplify motion; offscreen effects pause.

**How is it deployed?** A PythonAnywhere virtual environment installs requirements. WSGI imports Django, migrations build the SQLite schema, collectstatic prepares assets, and the Web tab maps `/static/` to the collected directory.

**What is original or creative?** The pulse-based visual identity connects ECG motion, a hospital workforce network and the product showcase. The operational design explains attendance clearly and keeps the animation-heavy public experience separate from quick administrative tasks.

**What are the limitations?** SQLite concurrency and high-load behaviour are not load-tested. PythonAnywhere and MySQL deployment are unverified. There is no patient-management, payroll, messaging or biometric integration. Approved leave reversal is intentionally not exposed. The dataset is fictional.

**What could be added later?** Audited leave reversal, richer approval workflows, schedule coverage rules, leave balances, secure password-reset delivery, more extensive accessibility testing and a production-grade database deployment for larger usage.
