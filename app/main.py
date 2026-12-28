
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.db.database import Base, engine
from app.models import Driver, HOSEvent, Audit, Violation
from app.api.v1.driver_registrations import (
    router as driver_registrations_router,
)
from app.api.v1.drivers import router as drivers_router
from app.api.v1.hos_logs import router as hos_logs_router
from app.api.v1.timelines import router as timelines_router
from app.api.v1.audits import router as audits_router
from app.api.v1.audit_history import router as audit_history_router
from app.api.v1.audit_details import router as audit_details_router
from app.api.v1.audit_comparison import router as audit_comparison_router
from app.api.v1.audit_summary import router as audit_summary_router
from app.api.v1.violations import router as violations_router
from app.api.v1.source_coverage import router as source_coverage_router
from app.api.v1.audit_analytics import router as audit_analytics_router
from app.api.v1.audit_export import router as audit_export_router
from app.api.v1.audit_timeline import router as audit_timeline_router
from app.api.v1.audit_investigation_export import (
    router as audit_investigation_export_router,
)
from app.api.v1.audit_review import router as audit_review_router
from app.api.v1.carriers import router as carriers_router
from app.api.v1.evidence import router as evidence_router
from app.api.v1.audit_schedules import router as audit_schedules_router

from app.services.audit_background_scheduler import (
    start_background_scheduler,
    stop_background_scheduler,
)
from app.api.v1.notifications import router as notifications_router
from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.password import router as password_router
from app.api.v1.driver_location import (
    router as driver_locations_router,
)
from app.api.v1.gps_devices import router as gps_devices_router
from app.api.v1.gps_tracking import router as gps_tracking_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    start_background_scheduler()
    app.state.scheduler_enabled = True

    try:
        yield
    finally:
        stop_background_scheduler()
        app.state.scheduler_enabled = False


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Driver HOS compliance auditing and violation detection API.",
    lifespan=lifespan,
)

app.include_router(drivers_router, prefix="/api/v1")
app.include_router(driver_registrations_router, prefix="/api/v1")
app.include_router(hos_logs_router, prefix="/api/v1")
app.include_router(timelines_router, prefix="/api/v1")
app.include_router(audits_router, prefix="/api/v1")
app.include_router(audit_history_router, prefix="/api/v1")
app.include_router(audit_comparison_router, prefix="/api/v1")
app.include_router(audit_details_router, prefix="/api/v1")
app.include_router(audit_summary_router, prefix="/api/v1")
app.include_router(source_coverage_router, prefix="/api/v1")
app.include_router(gps_devices_router, prefix="/api/v1")
app.include_router(gps_tracking_router, prefix="/api/v1")
app.include_router(violations_router, prefix="/api/v1")
app.include_router(audit_analytics_router, prefix="/api/v1")
app.include_router(audit_export_router, prefix="/api/v1")
app.include_router(audit_timeline_router, prefix="/api/v1")
app.include_router(
    audit_investigation_export_router,
    prefix="/api/v1",
)
app.include_router(audit_review_router, prefix="/api/v1")
app.include_router(carriers_router, prefix="/api/v1")
app.include_router(evidence_router, prefix="/api/v1")
app.include_router(audit_schedules_router, prefix="/api/v1")
app.include_router(notifications_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(password_router, prefix="/api/v1")
app.include_router(driver_locations_router, prefix="/api/v1")
@app.get("/")
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
