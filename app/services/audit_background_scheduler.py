
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.db.database import SessionLocal
from app.services.audit_schedule_runner_service import (
    run_due_audit_schedules,
)

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="UTC")


def process_due_audit_schedules():
    """Run one batch of due schedules using a dedicated DB session."""

    db = SessionLocal()

    try:
        results = run_due_audit_schedules(
            db=db,
            batch_size=20,
        )

        if results:
            logger.info(
                "Scheduled audit batch completed: %s",
                results,
            )

    except Exception:
        logger.exception("Background scheduled audit batch failed.")

    finally:
        db.close()


def start_background_scheduler():
    if scheduler.running:
        return

    scheduler.add_job(
        process_due_audit_schedules,
        trigger=IntervalTrigger(seconds=60),
        id="hos_audit_schedule_runner",
        name="HOS scheduled audit execution",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )

    scheduler.start()
    logger.info("HOS background scheduler started.")


def stop_background_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=True)
        logger.info("HOS background scheduler stopped.")

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.db.database import SessionLocal
from app.services.audit_schedule_runner_service import (
    run_due_audit_schedules,
)
from app.services.audit_due_notification_service import (
    create_due_soon_notifications,
)

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="UTC")


def process_due_audit_schedules():
    """Process due audits and upcoming schedule notifications."""

    db = SessionLocal()

    try:
        results = run_due_audit_schedules(
            db=db,
            batch_size=20,
        )

        if results:
            logger.info(
                "Scheduled audit batch completed: %s",
                results,
            )

    except Exception:
        logger.exception("Background scheduled audit batch failed.")

    try:
        notification_count = create_due_soon_notifications(db=db)

        if notification_count:
            logger.info(
                "Created %s audit due-soon notification(s).",
                notification_count,
            )

    except Exception:
        db.rollback()
        logger.exception(
            "Background due-soon notification processing failed."
        )

    finally:
        db.close()


def start_background_scheduler():
    if scheduler.running:
        return

    scheduler.add_job(
        process_due_audit_schedules,
        trigger=IntervalTrigger(seconds=60),
        id="hos_audit_schedule_runner",
        name="HOS scheduled audit execution",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )

    scheduler.start()
    logger.info("HOS background scheduler started.")


def stop_background_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=True)
        logger.info("HOS background scheduler stopped.")
