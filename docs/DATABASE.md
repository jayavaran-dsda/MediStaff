# Database configuration and data rules

## Environment selection

`config/settings.py` reads `.env` from the project root with python-dotenv. Existing process environment variables take precedence. Secret keys and database passwords are never included in source control.

| Setting | Local MySQL | Free PythonAnywhere |
|---|---|---|
| DB_ENGINE | mysql | sqlite |
| DB_NAME | medistaff | Not used; file is `db.sqlite3` |
| DB_USER / DB_PASSWORD | Local dedicated account | Not used |
| DB_HOST / DB_PORT | 127.0.0.1 / 3306 | Not used |
| Driver | mysqlclient | Python built-in sqlite3 |
| Charset | utf8mb4 | SQLite Unicode |

MySQL uses strict SQL mode. ORM operations, indexes and migrations are compatible with Django's MySQL and SQLite backends; no database-specific reporting SQL is used. SQLite is the tested backend; MySQL integration still needs verification on your machine.

## Relationships

- A Django User can have zero or one Staff record; a Staff record can have zero or one linked User.
- Department → many Staff records. Department deletion is protected while staff remain assigned.
- Staff → Attendance, Leave and Schedule records. Historical records protect the staff record from permanent deletion.
- Leave optionally references its reviewer. Activity optionally references its actor.
- LoginAttempt stores a hash of the attempted username, count and time for a modest database-backed login throttle.

Archive employees to preserve history. Archiving also disables their linked login. Setting employment status back to Active does not automatically re-enable the account; an administrator explicitly restores login access in Administration.

## Attendance and leave

Attendance dates cannot be future dates or precede joining. Present/late may omit times; when supplied, check-in must belong to the attendance date. Check-out can be the next day, must be later than check-in, and is capped at 24 hours. Times cannot be in the future.

Absent and Leave records cannot carry times. Leave attendance requires a matching approved leave. Another attendance status cannot be recorded over an approved leave.

Approval verifies all conflicts, then writes past/current attendance as Leave in the same transaction. Future attendance is not created. The dashboard independently uses approved date ranges, so today’s approved leave is correctly represented even if the request was approved earlier.

For persisted attendance reports after future leave dates have elapsed, run:

```bash
python manage.py sync_leave_attendance
```

It fills missing elapsed leave attendance only and is idempotent. It needs no scheduled worker. Run it before exporting historical attendance for the most complete materialized record set. A later feature could perform this maintenance through an explicit administrator button.

Pending requests can be edited or cancelled. Approved/rejected/cancelled requests are historical and immutable through the UI. Approved leave reversal is intentionally unsupported; correct exceptional administrative mistakes through a controlled data correction with a backup.

## Attendance denominators

- Dashboard coverage: present + late **today** divided by active employees whose joining date is today or earlier. Unrecorded = eligible employees minus recorded or approved-leave-covered employees. Late is included in present and shown separately.
- Employee history: present + late divided by all recorded non-leave attendance days. Missing dates do not enter the denominator.
- Reports show actual recorded rows. Date filters use staff joining date, attendance date, leave start date or shift date. Department reports ignore dates because departments have no date field.

## Overnight shifts

When end time is earlier than start time, end is on the next calendar day. Equal start/end times are invalid. Overlap checks include assignments from the previous and following day. Exact handovers, such as a shift ending at 06:00 and another beginning at 06:00, are allowed. Approved leave covers complete local calendar days, so a night shift entering a leave day conflicts.

## Transactions and concurrency

Application writes run in transactions. Related operations lock the employee row where the backend supports row locks, and attendance has a database unique constraint. SQLite has database-level write locking rather than row locks; it is suitable for this single-worker academic demonstration. This is not a load-tested multi-hospital scheduling service. Parallel-write conflict handling should be expanded before high-concurrency use.

## Switching databases

Changing DB_ENGINE does not transfer records. For this fictional demo, the simplest approach is to migrate a fresh destination database, then seed it again and set up accounts privately.

Do not copy a MySQL data folder into SQLite. If you need an actual data migration, back up the source and use Django serialization/import carefully, preserving auth relationships and excluding duplicate content types/permissions. This delivery does not include or claim a verified cross-engine data migration.

## Backup

For SQLite, stop the app or use SQLite's online backup API before copying `db.sqlite3`; copying a database during active writes is unsafe. Back up private uploaded portraits separately. Store backups privately outside the source repository. For MySQL use your normal database backup tooling. No backups or private databases are part of the ZIP.
