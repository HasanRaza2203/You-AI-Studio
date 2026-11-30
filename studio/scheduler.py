from pathlib import Path
import json
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from studio.projects import list_projects
from studio.production import produce_project
from studio.youtube import upload_video

_scheduler = None
logger = logging.getLogger("you_ai_studio.scheduler")


def _save_upload_status(workspace, project, status, **extra):
    path = Path(workspace) / "projects" / project["id"] / "project.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(status=status, **extra)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def process_queued_projects(cfg, workspace):
    """Process explicitly queued projects; upload only when the owner opted in."""
    queued = sorted(
        (project for project in list_projects(workspace) if project.get("status") == "queued"),
        key=lambda project: project.get("created_at", ""),
    )
    limit = max(1, int(cfg.get("scheduler", {}).get("max_projects_per_run", 1)))
    for project in queued[:limit]:
        try:
            output = produce_project(cfg, workspace, project)
            youtube = cfg.get("youtube", {})
            if youtube.get("enabled", False) and youtube.get("auto_upload_queued", False):
                token = Path(workspace) / "secrets" / "youtube_token.json"
                if not token.is_file():
                    _save_upload_status(
                        workspace,
                        project,
                        "rendered_review_required",
                        upload_error="Authorize YouTube in Settings before enabling automatic uploads.",
                    )
                    continue
                try:
                    video_id = upload_video(
                        cfg,
                        output,
                        project["title"],
                        f"{project['title']}\n\nCreated with You-AI-Studio.",
                        allow_interactive=False,
                    )
                    _save_upload_status(
                        workspace,
                        project,
                        "uploaded",
                        youtube_video_id=video_id,
                        youtube_url=f"https://www.youtube.com/watch?v={video_id}",
                    )
                except Exception as upload_error:
                    _save_upload_status(
                        workspace,
                        project,
                        "rendered_review_required",
                        upload_error=str(upload_error),
                    )
                    logger.exception("Automatic YouTube upload failed for %s", project.get("id"))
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
