from pathlib import Path
from datetime import datetime, timezone
import json, re, uuid

def list_projects(workspace):
    root = Path(workspace) / "projects"
    root.mkdir(parents=True, exist_ok=True)
    found = []
    for meta in root.glob("*/project.json"):
        try: found.append(json.loads(meta.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError): pass
    return sorted(found, key=lambda p: p.get("created_at", ""), reverse=True)

def create_project(workspace, title, topic, language, target_minutes):
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:36] or "documentary"
    project_id = datetime.now().strftime("%Y%m%d") + "-" + slug + "-" + uuid.uuid4().hex[:5]
    folder = Path(workspace) / "projects" / project_id
    (folder / "scenes").mkdir(parents=True)
    (folder / "assets").mkdir()
    data = {"id": project_id, "title": title.strip(), "topic": topic.strip(),
            "language": language, "target_minutes": int(target_minutes),
            "status": "created", "created_at": datetime.now(timezone.utc).isoformat()}
    (folder / "project.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data
