# Security Guidelines

## 1. Authentication

- API access requires authentication using JWT tokens.
- Tokens use the HS256 signing algorithm and have a limited lifetime.
- Password changes invalidate previously issued tokens through token-version checks.
- Passwords must be stored using secure password hashing.

## 2. Role-Based Access Control

The application supports the following roles:

- `ADMIN`
- `COMPLIANCE_MANAGER`
- `AUDITOR`
- `VIEWER`
- `DRIVER`

Access to API endpoints and frontend pages must be restricted according to the user's assigned role. Drivers must only access their own permitted records and location information.

## 3. Secret Management

- Never commit `.env` files, credentials, API keys, JWT secrets, or database passwords.
- Use `.env.example` files containing placeholders only.
- Generate unique, strong secrets for each deployment.
- Do not reuse development credentials in production.
- Rotate credentials immediately if they are exposed.

## 4. Database Security

- Use a dedicated database account with only the permissions required by the application.
- Do not expose PostgreSQL publicly unless strictly required and protected.
- Restrict database network access to trusted application hosts.
- Maintain regular backups and periodically test database restoration.
- Never delete production database volumes during routine deployment or maintenance.

## 5. Production Configuration

Before production deployment:

- Set `DEBUG=False`.
- Configure allowed hosts and trusted origins.
- Use HTTPS for all application traffic.
- Enable secure session and CSRF cookies.
- Configure appropriate HSTS and SSL redirect settings.
- Store secrets in the deployment platform's secret manager or protected environment variables.
- Disable development-only services and debugging endpoints where appropriate.

## 6. GPS and Location Data

- Treat driver location data as sensitive operational information.
- Restrict location history access according to role and driver ownership.
- GPS device authentication uses device tokens; raw device tokens should not be stored or logged.
- Use HTTPS or another secure transport for device telemetry.
- Define location-data retention and access policies before production use.

## 7. Logging and Monitoring

- Do not log passwords, JWTs, device tokens, or other secrets.
- Monitor authentication failures and unauthorized access attempts.
- Protect application logs from unauthorized access.
- Configure log rotation and retention policies.

## 8. Deployment Readiness

This document describes security requirements and precautions. Production security is not considered complete until the deployment environment has been configured, tested, and reviewed.

The production deployment must include:

- HTTPS and valid TLS certificates.
- Secure environment configuration.
- Restricted database access.
- Verified backup and recovery procedures.
- Production Django and API settings.
- Access-control and authentication testing.
