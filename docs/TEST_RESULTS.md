# Delivery verification and known limitations

Verification completed 3 December 2026 (India time). This report records actual checks; it does not claim live PythonAnywhere deployment or a formal security/accessibility certification.

## Environment

- Python 3.12.16, Django 5.2.20, Pillow 12.3.0, python-dotenv 1.2.2.
- SQLite database. No MySQL server or PythonAnywhere account was connected.
- Chrome browser for visual/interaction checks.
- All frontend assets bundled locally.

## Backend: 40 tests passed

`python manage.py test workforce --verbosity 2` completed successfully: **40 tests, 5.095 seconds, OK**, no Django system-check issues. The exact test log is included as `backend-tests.txt`.

| Coverage | Result |
|---|---|
| Public pages and protected routes | Pass |
| Login, bad credentials, throttling, POST-only logout | Pass |
| Administrator, HR and Staff permissions | Pass |
| Employee ownership and salary privacy | Pass |
| Staff create/edit/archive/controlled deletion | Pass |
| Duplicate email/ID and required field validation | Pass |
| Archive disables linked login | Pass |
| Department create/edit/delete and assigned-staff protection | Pass |
| Attendance create/edit/delete and database uniqueness | Pass |
| Future/joining dates and overnight check-in/out validation | Pass |
| Missing attendance remains unrecorded | Pass |
| Leave submission, own-record enforcement, cancellation and rejection | Pass |
| Approval, self-review restriction and elapsed attendance creation | Pass |
| Approved leave immutability and conflicting attendance | Pass |
| Leave overlap and date validation | Pass |
| Overnight schedule overlap, adjacent handover and leave conflicts | Pass |
| Shift create/edit/delete and inactive-employee restriction | Pass |
| Reports, filters, CSV and formula-injection escaping | Pass |
| Search, sorting, filtering, pagination and malformed filter values | Pass |
| Valid portrait upload, private access and guessed-path denial | Pass |
| Invalid/oversized image rejection | Pass |
| Profile cannot alter salary or department | Pass |
| Password change and CSRF rejection | Pass |
| Account creation, role updates and self-role protection | Pass |
| Custom 403/404 rendering | Pass |
| Demo seed idempotence and refresh preserves unrelated data | Pass |
| Elapsed leave attendance synchronization is idempotent | Pass |

The first test run found a CSV escaping edge case for a leading tab; it was corrected before the final run. Pagination ordering warnings were also corrected. A date-validation guard was added so missing required joining dates return form errors rather than an exception.

## Configuration and clean-install checks

- `manage.py check`: passed, no issues.
- `manage.py makemigrations --check --dry-run`: no changes detected.
- `DJANGO_DEBUG=False python manage.py check --deploy`: passed, no issues.
- Clean release copy: created a fresh `.env`, applied all migrations, seeded demo data, re-ran seeding without duplicating data, collected static files and passed production checks.
- Clean public home/login responses: HTTP 200 using Django test client.
- Clean generated dataset: 60 employees with 60 unique full names, 10 departments, 1,684 attendance records, 35 leave requests and 650 shifts. Record counts vary if demo-generation logic or initial data is changed.
- All 21 explicit template static-asset references and first-party CSS file references resolved locally.
- JavaScript syntax checks passed for core UI, dashboard and motion scripts. Major vendor bundles were also syntax-checked during asset preparation.
- `node scripts/check_motion.cjs`: reduced-motion and Save-Data branches avoid automatic video playback, intro timers and GSAP initialization. This is an optional development test; Node is not a deployment dependency.

## Browser checks

The live public home and login pages were inspected in Chrome. The hero video, local imagery, font, intro, page transition, ecosystem navigation and clickable workforce nodes were checked. The Doctors node correctly changed the feature heading and description. After fixes, the final inspected public page produced no site-origin JavaScript errors or warnings.

Authenticated management pages were rendered from the actual Django templates with a Django test client and fictional records, then inspected as temporary static QA snapshots. They were not a separate handcrafted dashboard. Browser checks covered charts, notification expansion, quick-navigation filtering, light/dark switching and mobile sidebar expansion. Login and operational writes were verified with Django tests; a fully signed-in browser end-to-end CRUD session was **not** performed.

Representative responsive checks:

| Surface | Width | Observation |
|---|---:|---|
| Public landing | Desktop, approximately 1360 px | Video, headline, interface cards, scroll sections and ecosystem render |
| Public landing | 390 px frame | Readable mobile layout; body has no horizontal overflow; poster default |
| Login | Desktop | Split photography/form layout, labels and password control render |
| Dashboard | Desktop | KPIs, charts, notifications, command palette and both themes render |
| Dashboard | 390 px frame | Two-column KPIs, stacked panels and functional overlay sidebar |
| Dashboard | 768 px frame | Tablet layout, no body horizontal overflow |
| Employee form | 390 px frame | Single-column labelled controls, no body horizontal overflow |
| Shift planner | 768 px frame | Weekly calendar scrolls within its panel; no body horizontal overflow |

Responsive frames tested actual CSS viewport breakpoints. They do not substitute for physical iOS/Android device testing. The initial horizontal showcase overflow was fixed by clipping its intended moving track to its section. An unnecessary GSAP target warning and an incorrect font path were corrected before delivery.

## Media checks

Three WebP healthcare photographs, a poster and a genuine 9-second 1280×720 H.264 silent MP4 are bundled with source/creator attribution. The video was checked with ffprobe and its first frame visually inspected. Total bundled media, font and vendor assets are approximately 2.4 MiB. No runtime hotlink is required.

## Unverified or deliberately limited

1. **PythonAnywhere live deployment:** not performed. Official restrictions and setup documentation were checked; the project and WSGI guide are provided for deployment.
2. **MySQL integration and Windows execution:** configurations/instructions are included, but the delivered run used Linux and SQLite. Install and run the tests on your MySQL/Windows setup to verify that environment.
3. **Full browser end-to-end authentication/CRUD:** covered at Django client level, not through a logged-in browser session.
4. **OS-level reduced-motion emulation and physical devices:** code paths were smoke-tested and CSS fallbacks inspected; no comprehensive OS/device matrix was run.
5. **Performance/security/accessibility audits:** no load test, formal penetration test, Lighthouse score or WCAG conformance claim. Keyboard labels, semantic forms, visible focus, ownership checks and reduced-motion support are implemented.
6. **Concurrency:** transactions and employee-row locks are used where supported. SQLite uses database-level locking; concurrent multi-user scheduling under load is unverified.
7. **Leave maintenance:** future approved leave appears in dashboard coverage directly. Run `sync_leave_attendance` after dates elapse to materialize missing leave rows before historical attendance exports.
8. **Leave reversal:** approved/rejected/cancelled requests are immutable through the UI. There is no audited reversal workflow.
9. **Optional extras:** no email/SMS service, onboarding tour, drag-and-drop dashboard personalisation, or cross-module record search. The command palette searches navigation destinations. Lottie is bundled but the delivered motion uses SVG/CSS/Canvas/GSAP.
10. **Demo/clinical scope:** all generated staff data is fictional; the project does not handle patients, clinical decisions, payroll or biometric integrations.

## Reproduce the checks

```bash
python manage.py check
python manage.py test workforce
python manage.py makemigrations --check --dry-run
python manage.py collectstatic --noinput
```

Run `python manage.py check --deploy` with a production `.env` (`DJANGO_DEBUG=False`). Local development intentionally enables DEBUG and disables HTTPS-only cookies, so deployment warnings in that local configuration are expected.
