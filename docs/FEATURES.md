# Feature and presentation guide

## A short demonstration route

1. Open the public landing page. The first visit in a browser session has a skippable ECG intro, then a locally bundled hospital video.
2. Scroll through the platform cards and pinned workforce ecosystem on a wide desktop. Select Doctors, Nurses, Departments or another node to change the explanatory panel.
3. Open the workspace. The split login screen has a password visibility control and normal Django validation.
4. On the dashboard, explain the actual database counters, the distinction between absent and unrecorded attendance, and the coverage denominator.
5. Open Staff directory, search an employee, filter a department, then view their profile. Show the department cards and staff drill-down.
6. Mark attendance, create a shift, and demonstrate a validation error with an overlapping shift. For night shifts, an earlier end time means next-day completion.
7. Sign in as staff in a separate browser session, request leave, then review it as a different manager. Conflicting shifts must be resolved first.
8. Filter a report and export CSV. Show the print layout.
9. Try `Ctrl/Cmd + K`, notifications, theme switching and the mobile sidebar.
10. Explain the role checks and SQLite free-hosting decision using the viva notes.

## Public experience

- Healthcare-only visual direction in navy, medical blue, teal, mint and white.
- Real 9-second muted hospital video with a matching poster and a play/pause button. Mobile, data-saving and reduced-motion contexts default to the poster.
- Session-only, skippable ECG opening; word reveals; glass interface cards; canvas particles; magnetic buttons; lightweight card perspective.
- GSAP ScrollTrigger desktop horizontal/pinned showcase, parallax, image mask reveal, dashboard perspective and animated SVG/chart paths.
- Interactive eight-node workforce ecosystem. Nodes support click and keyboard activation; explanatory copy is announced through an aria-live region.
- Fictional public statistics and mockup numbers are explicitly labelled. No invented clinical outcomes or patient records.
- Graceful base HTML/CSS experience if enhancement libraries are unavailable.

## Management experience

The workspace shares the brand but keeps motion brief. There are database-driven counters, Chart.js charts, a notification dropdown showing pending requests, a command palette for page navigation, fullscreen support where the browser permits it, persistent theme selection and a responsive collapsible sidebar.

The command palette searches navigation destinations. Employee search is on the staff, attendance, leave, schedule and report pages; the palette is not a cross-database full-text search engine.

### Staff and department records

The employee model covers ID, name, unique email, phone, gender, date of birth, address, department, designation, qualification, experience, joining date, salary, status, portrait, and timestamps. Contact and photo self-service is limited to the linked employee. Salary is shown only to managers. Portrait uploads are validated for format, size and pixel count and served through permission-checked routes.

Archiving preserves history and disables the linked login. Only administrators can permanently delete an already inactive employee, and protected historical rows prevent deletion. Department changes are administrator-only; HR can browse them. Empty departments can be deleted after confirmation.

### Attendance

Present, Absent, Late and Leave statuses have explicit validation. Filtering supports employee, department, date and status. Filtered counts and pagination accompany the table. Duplicate employee/date records are blocked at both application and database levels. No automatic classification of missing attendance as absence occurs.

### Leave

Staff can submit, edit and cancel their own pending requests. Managers can create requests for employees and review pending requests. Overlapping pending/approved ranges are rejected. A manager cannot review their own request. Approval checks recorded presence and shifts, records the reviewer and preserves history. Approved/rejected/cancelled requests cannot be edited through the UI.

### Shifts

Daily filtering and a weekly calendar coexist with a paginated assignment table. Calendar columns show up to 25 filtered assignments per day; the table remains available for all matching records. Morning, Evening and Night are colour-coded. Start/end times are editable. Overnight overlap and leave checks run on the backend.

### Reporting

Staff, department, attendance, leave and schedule reports share filters, database counts, departmental bar charts, CSV export and printing. CSV includes all matching rows; print includes the currently displayed page. Potential formula prefixes are escaped. Sensitive salary/contact/address data is intentionally excluded from generic exports.

### Administration

Administrators create accounts with Django password validation and assign one of three roles. Staff accounts require a linked employee. Account access can be edited or disabled; users cannot change their own role through that screen. Superuser changes use Django's administration console. Normal employee operations remain in the application to enforce service-level rules.

## Deliberate boundaries

- No payroll calculation, patient record storage, clinical advice, SMS/email delivery, live biometric attendance or external hospital-system integration.
- No email password-reset service; a superuser resets account passwords through Django administration. Users can change their own current password.
- No public demo password. The sample setup prompts privately.
- No fake skeleton loading delays, placeholder buttons or pretend integrations.
- No separate onboarding tour or dashboard drag-and-drop personalization. These were optional enhancements in the brief.
- Lottie is bundled for future custom animations, but the delivered medical motion uses SVG, CSS, Canvas and GSAP; no external Lottie asset is required.
- No PDF report generator dependency: use the browser print dialogue to save a report page as PDF.

See `DATABASE.md` for the precise attendance and scheduling rules and `TEST_RESULTS.md` for verified and unverified checks.
