# UCRMS — University Course Registration and Management System
ITM 427 Software Engineering project, based on the supplied case study.

## Features
- Role-based student, faculty and administrator login
- Student course catalogue, registration, drop and published-result view
- Duplicate-registration and course-capacity checks
- Faculty attendance entry, grade entry and grade publication
- Administrator creation of departments, semesters, users and courses
- Audit log records, health endpoint, MySQL 8.0 schema and Render deployment blueprint

## Local setup
Python 3.11+:
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Windows PowerShell: $env:FLASK_APP="app"
# macOS/Linux: export FLASK_APP=app
flask init-db
flask run
```
Open http://127.0.0.1:5000.

## Demo accounts
Created by `flask init-db` on an empty database:
| Role | Email | Temporary password |
|---|---|---|
| Administrator | admin@ucrms.local | Demo@12345 |
| Student | student@ucrms.local | Demo@12345 |
| Faculty | faculty@ucrms.local | Demo@12345 |

All demo users share the temporary password. Change it before public deployment. Never load real student data into this prototype.

## Free hosting / free subdomain
A Render blueprint is included in `render.yaml`. To deploy, the account owner must:
1. Push this project to a GitHub repository.
2. Sign in to Render and select **New + → Blueprint**.
3. Connect/authorize the GitHub repository and deploy the blueprint.
4. Wait for the service to become Live; Render then allocates a free `*.onrender.com` subdomain. The blueprint uses SQLite only for a short-lived demonstration because Render Free Postgres databases expire after 30 days; local SQLite data on the free web service is ephemeral and can be lost on restart/redeploy.
5. Open the live URL and verify `/health` returns `{"status":"ok"}`.

The free subdomain is allocated only after deployment. This environment cannot sign up for or authorize third-party accounts, accept terms, or publish to your GitHub/Render accounts. Render's free plan quotas and availability can change. Free web services may sleep when idle; free database retention/limits must be checked in Render before relying on it.

## Database
- Local demo: SQLite (`sqlite:///ucrms.db`).
- Render free blueprint: SQLite demonstration database. Render free web services have ephemeral filesystems, so demo data can be lost after restarts, spin-downs or redeployments. Do not use this free deployment for durable academic records.
- `ucrms_schema.sql`: separate MySQL 8.0 schema file for the SQL deliverable. The MySQL schema is not the database engine used by the Render blueprint.

## Prototype limitations / next steps
- Prerequisite checking, credit-limit enforcement, timetable conflict detection and official academic policy rules need full university policy data; this prototype does not claim those are complete.
- External email/SMS notifications are not integrated; audit records capture important events.
- Before production use, add CSRF protection, rate limiting, password reset, account lifecycle management, backups/restore drills, privacy/accessibility review, monitoring, and security testing.
