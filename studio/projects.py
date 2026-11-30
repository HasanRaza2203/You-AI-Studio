from pathlib import Path
from datetime import datetime, timezone
import json
import re
import uuid


def list_projects(workspace):
    root = Path(workspace) / "projects"
    root.mkdir(parents=True, exist_ok=True)
    found = []
    for meta in root.glob("*/project.json"):
        try:
            found.append(json.loads(meta.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
    return sorted(found, key=lambda project: project.get("created_at", ""), reverse=True)


def create_project(
    workspace,
    title,
    topic,
    language,
    target_minutes,
    source_script="",
    character_bible="",
    video_format="long_form",
):
    title = str(title).strip()
    topic = str(topic).strip()
    if not title:
        raise ValueError("A project title is required.")
    if not topic and not str(source_script).strip():
        raise ValueError("Enter a topic brief or provide a source script.")
    if language not in ("Hindi", "English"):
        raise ValueError("The installed voice profiles currently support Hindi and English.")
    if video_format not in ("long_form", "short_vertical"):
        raise ValueError("Unsupported video format.")
    target_minutes = max(1, int(target_minutes))
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:36] or "documentary"
    project_id = datetime.now().strftime("%Y%m%d") + "-" + slug + "-" + uuid.uuid4().hex[:5]
    folder = Path(workspace) / "projects" / project_id
    (folder / "scenes").mkdir(parents=True)
    (folder / "assets").mkdir()
    data = {
        "id": project_id,
        "title": title,
        "topic": topic or title,
        "language": language,
        "target_minutes": target_minutes,
        "source_script": str(source_script or "").strip(),
        "character_bible": str(character_bible or "").strip(),
        "video_format": video_format,
        "status": "created",
        "script_generation_complete": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    (folder / "project.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return data
