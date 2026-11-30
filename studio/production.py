from pathlib import Path
import json
from studio.pipeline import generate_script, generate_voice
from studio.media import render_video
from studio.comfyui import generate_scene_images


def _set_status(folder, status, **extra):
    path = folder / "project.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(status=status, **extra)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def produce_project(cfg, workspace, project):
    """Run the local draft pipeline. Publishing is deliberately not automatic."""
    folder = Path(workspace) / "projects" / project["id"]
    try:
        _set_status(folder, "processing")
        current = json.loads((folder / "project.json").read_text(encoding="utf-8"))
        has_script_files = (folder / "scenes.json").is_file() and (folder / "narration.txt").is_file()
        script_complete = current.get("script_generation_complete", has_script_files)
        if not has_script_files or not script_complete:
            generate_script(cfg, workspace, current)
        if not (folder / "narration.wav").is_file():
            generate_voice(cfg, workspace, current)
        if cfg.get("visuals", {}).get("enabled", False):
            generate_scene_images(cfg, workspace, current)
        output = render_video(cfg, workspace, current)
        _set_status(folder, "rendered_review_required", output_file=str(output))
        return output
    except Exception as exc:
        _set_status(folder, "failed", last_error=str(exc))
        raise
