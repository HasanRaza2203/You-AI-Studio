from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from pathlib import Path
import json
import logging

_scheduler = None
logger = logging.getLogger("you_ai_studio.scheduler")

def process_queued_projects(cfg, workspace):
    """Process only projects explicitly placed in the local queue by the owner."""
    from studio.projects import list_projects
    from studio.pipeline import generate_script, generate_voice
    from studio.media import render_video
    for project in list_projects(workspace):
        if project.get("status") != "queued":
            continue
        folder = Path(workspace) / "projects" / project["id"]
        meta_path = folder / "project.json"
        try:
            if not (folder / "script.md").exists(): generate_script(cfg, workspace, project)
            if not (folder / "narration.wav").exists(): generate_voice(cfg, workspace, project)
            if cfg.get("visuals", {}).get("enabled", False):
                from studio.comfyui import generate_scene_images
                generate_scene_images(cfg, workspace, project)
            render_video(cfg, workspace, project)
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["status"] = "rendered_review_required"
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            logger.exception("Scheduled processing failed for %s", project.get("id"))
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                meta["status"] = "failed"
                meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            except Exception: logger.exception("Could not save failure state")

def start_scheduler(cfg, workspace):
    global _scheduler
    settings = cfg.get("scheduler", {})
    if not settings.get("enabled", False): return None
    if _scheduler and _scheduler.running: return _scheduler
    hour, minute = settings.get("daily_time", "08:00").split(":")
    _scheduler = BackgroundScheduler(timezone=settings.get("timezone", "Asia/Kolkata"))
    _scheduler.add_job(process_queued_projects, CronTrigger(hour=int(hour), minute=int(minute)),
                       args=[cfg, workspace], id="daily_local_production",
                       replace_existing=True, max_instances=1, coalesce=True)
    _scheduler.start()
    return _scheduler
