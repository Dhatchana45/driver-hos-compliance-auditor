# System Architecture

## 1. Overview

Driver HOS Compliance & Violation Auditor is a web application composed of a Django frontend, FastAPI backend, and PostgreSQL database.

## 2. Architecture Components

### Django Frontend
- Provides the web interface.
- Implements role-based navigation and dashboards.
- Communicates with the FastAPI backend.
- Maintains Django sessions and frontend authentication state.

### FastAPI Backend
- Provides REST API endpoints.
- Handles authentication and authorization.
- Manages drivers, carriers, HOS records, audits, GPS, and reports.
- Applies HOS compliance rules.
- Generates CSV, Excel, and PDF exports.

### PostgreSQL Database
- Stores application data.
- Stores driver, carrier, HOS, audit, evidence, and GPS records.
- Uses SQLAlchemy for database operations.
- Uses Alembic for schema migrations.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Frontend | Django |
| UI | Bootstrap 5 |
| Backend | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Authentication | JWT |
| Testing | Pytest |
| Deployment support | Docker Compose |

## 4. Authentication and Authorization

The application supports these roles:

- ADMIN
- COMPLIANCE_MANAGER
- AUDITOR
- VIEWER
- DRIVER

The backend enforces authorization for protected API operations. Driver access is restricted to permitted driver-specific resources.

JWT authentication is used for API access. Password changes invalidate previous tokens through token versioning.

## 5. HOS Processing

The system supports:

1. HOS event ingestion.
2. Driver event history.
3. Timeline generation.
4. Compliance auditing.
5. Violation identification.
6. Coverage assessment.
7. Audit summaries and comparisons.
8. Evidence and audit review workflows.
9. Scheduled audits and notifications.

HOS statuses include OFF_DUTY, SLEEPER_BERTH, DRIVING, and ON_DUTY_NOT_DRIVING.

Audit outcomes include COMPLIANT, VIOLATION, and INDETERMINATE.

## 6. GPS Architecture

Two location mechanisms are supported:

### Browser-Based Driver Location
Driver location information can be submitted through the driver-facing application.

### GPS Device Telemetry
Registered GPS devices can submit telemetry through the GPS ingestion API using device authentication.

The application-level ingestion workflow has been tested using simulated telemetry. Physical hardware and vendor-specific communication protocols remain future integration work.

## 7. Reporting

The backend supports:
- CSV exports.
- Excel exports.
- PDF reports.
- Audit comparisons.
- Investigation reports.
- Driver analytics.

## 8. Deployment Considerations

Production deployment requires:

- Production environment variables.
- Strong secret management.
- HTTPS configuration.
- Production Django settings.
- Restricted database network access.
- Persistent database storage.
- Database backup and recovery procedures.
- Application logging and monitoring.

The current localhost configuration is intended for development, not public production deployment.