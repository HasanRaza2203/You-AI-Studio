from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from studio.projects import list_projects
from studio.production import produce_project
import logging

_scheduler = None
logger = logging.getLogger("you_ai_studio.scheduler")


def process_queued_projects(cfg, workspace):
    """Process only projects explicitly placed in the local queue by the owner."""
    for project in list_projects(workspace):
        if project.get("status") != "queued":
            continue
        try:
            produce_project(cfg, workspace, project)
        except Exception:
            logger.exception("Scheduled processing failed for %s", project.get("id"))


def start_scheduler(cfg, workspace):
    global _scheduler
    settings = cfg.get("scheduler", {})
    if not settings.get("enabled", False):
        if _scheduler and _scheduler.running:
            _scheduler.shutdown(wait=False)
        _scheduler = None
        return None
    if _scheduler and _scheduler.running:
        return _scheduler
    hour, minute = settings.get("daily_time", "08:00").split(":")
    _scheduler = BackgroundScheduler(timezone=settings.get("timezone", "Asia/Kolkata"))
    _scheduler.add_job(
        process_queued_projects,
        CronTrigger(hour=int(hour), minute=int(minute)),
        args=[cfg, workspace],
        id="daily_local_production",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    return _scheduler
