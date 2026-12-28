# Driver HOS Compliance & Violation Auditor

A web-based application for managing driver Hours of Service (HOS) records, auditing regulatory compliance, identifying violations, managing evidence, and monitoring driver locations.

## Project Status

**Release stage:** Feature-complete development baseline
**Version:** 1.0.0
**Status:** Production preparation in progress

Live hardware GPS integration and deployment to a production server remain future activities.

## Technology Stack

| Layer | Technology |
|---|---|
| Backend API | Python, FastAPI |
| Frontend | Python, Django, Bootstrap 5 |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| Authentication | JWT |
| Testing | Pytest |
| Containerization | Docker Compose |
| Reporting | CSV, Excel, PDF |

## Main Features

- User authentication and role-based access control.
- Roles: ADMIN, COMPLIANCE_MANAGER, AUDITOR, VIEWER, DRIVER.
- Driver registration, approval, and management.
- Carrier management.
- HOS event ingestion and event history.
- Driver HOS timelines.
- HOS compliance audits and violation detection.
- Coverage assessment and audit history.
- Audit summaries, analytics, and comparisons.
- Audit reviews and evidence management.
- Scheduled audits and notifications.
- CSV, Excel, and PDF exports.
- Browser-based driver location tracking.
- GPS device registration and telemetry ingestion.
- Role-based Django dashboards and navigation.

## Architecture

The application consists of three primary components:

1. **Django frontend:** Provides the web interface and role-based user experience.
2. **FastAPI backend:** Provides authentication, business logic, HOS auditing, GPS, reporting, and REST API endpoints.
3. **PostgreSQL database:** Stores application and operational data.

The Django frontend communicates with FastAPI through HTTP API requests. FastAPI uses SQLAlchemy to access PostgreSQL.

The Django application currently maintains its own local Django database separately.

## Project Structure

```text
Driver Hours of Service/
├── alembic/
│   └── versions/
├── app/
│   ├── api/
│   ├── core/
│   ├── db/
│   ├── models/
│   ├── rules/
│   ├── schemas/
│   ├── scripts/
│   ├── services/
│   └── utils/
├── docs/
├── frontend/
│   ├── accounts/
│   ├── audit_reviews/
│   ├── carriers/
│   ├── config/
│   ├── drivers/
│   ├── driver_registrations/
│   ├── evidence/
│   ├── gps_devices/
│   ├── hos_audits/
│   ├── hos_logs/
│   ├── hos_schedule_ui/
│   ├── hos_timeline/
│   ├── notifications/
│   └── reports/
├── tests/
├── .env.example
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── requirements.txt
└── README.md
