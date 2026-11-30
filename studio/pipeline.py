from pathlib import Path
import json
import re
import subprocess
import requests

def _save_meta(folder, changes):
    meta_path = folder / "project.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta.update(changes)
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

def generate_script(cfg, workspace, project):
    prompt = f"""Create a fact-conscious documentary script in {project['language']}.
Title: {project['title']}
Research brief: {project['topic']}
Target duration: {project['target_minutes']} minutes.
Return ONLY valid JSON with this exact structure:
{{
 "opening_hook": "spoken opening",
 "research_checklist": ["claim that needs independent verification"],
 "scenes": [
  {{"title":"scene title","narration":"spoken narration paragraph(s)",
    "visual_prompt":"detailed visual direction for a still image",
    "on_screen_text":"short readable caption",
    "duration_seconds":45}}
 ],
 "closing": "spoken closing"
}}
Use enough scenes for the requested duration. Do not invent dates, quotations, sources,
financial figures or statistics. Mark uncertain statements [VERIFY]. Avoid fake citations.
Keep narration natural and ready for text-to-speech."""
    url = cfg["ai"]["ollama_url"].rstrip("/") + "/api/generate"
    res = requests.post(url, json={"model": cfg["ai"]["ollama_model"], "prompt": prompt,
                                   "stream": False, "format": "json",
                                   "options": {"temperature": 0.55}},
                        timeout=cfg["ai"]["timeout_seconds"])
    res.raise_for_status()
    raw = res.json().get("response", "").strip()
    try:
        data = json.loads(raw)
        scenes = data.get("scenes", [])
        if not isinstance(scenes, list) or not scenes:
            raise ValueError("No scenes returned")
        for i, scene in enumerate(scenes, 1):
            scene.setdefault("title", f"Scene {i}")
            scene.setdefault("narration", "")
            scene.setdefault("visual_prompt", "")
            scene.setdefault("on_screen_text", "")
            scene.setdefault("duration_seconds", 30)
            scene["duration_seconds"] = max(5, min(600, int(scene["duration_seconds"])))
    except (json.JSONDecodeError, ValueError, TypeError):
        # Keep a usable draft if the local model fails to follow the JSON contract.
        data = {"opening_hook": "", "research_checklist": ["Review every factual claim manually."],
                "scenes": [{"title": project["title"], "narration": raw,
                            "visual_prompt": "Documentary visual relevant to the topic",
                            "on_screen_text": project["title"], "duration_seconds": project["target_minutes"] * 60}],
                "closing": ""}
        scenes = data["scenes"]
    folder = Path(workspace) / "projects" / project["id"]
    (folder / "scenes").mkdir(exist_ok=True)
    (folder / "scenes.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    narration_parts = [data.get("opening_hook", "")]
    narration_parts += [s.get("narration", "") for s in scenes]
    narration_parts += [data.get("closing", "")]
    narration = "\n\n".join(x.strip() for x in narration_parts if x and x.strip())
    (folder / "narration.txt").write_text(narration, encoding="utf-8")
    md = [f"# {project['title']}", "", "## Research checks"]
    md += [f"- [ ] {x}" for x in data.get("research_checklist", [])]
    md += ["", "## Script", "", data.get("opening_hook", "")]
    for i, scene in enumerate(scenes, 1):
        md += ["", f"### {i}. {scene['title']}", "", scene["narration"],
               "", f"**Visual direction:** {scene['visual_prompt']}",
               f"**On-screen text:** {scene['on_screen_text']}",
               f"**Estimated duration:** {scene['duration_seconds']} seconds"]
    md += ["", "## Closing", "", data.get("closing", "")]
    (folder / "script.md").write_text("\n".join(md), encoding="utf-8")
    _save_meta(folder, {"status": "script_ready", "scene_count": len(scenes)})
    return folder / "script.md"

def generate_voice(cfg, workspace, project):
    folder = Path(workspace) / "projects" / project["id"]
    narration_file = folder / "narration.txt"
    if not narration_file.exists():
        raise RuntimeError("Generate the structured script first.")
    model = cfg["voice"].get("piper_model", "")
    if not model or not Path(model).is_file():
        raise RuntimeError("Set a valid Piper .onnx voice model path in Settings.")
    narration = narration_file.read_text(encoding="utf-8")
    output = folder / "narration.wav"
    subprocess.run([cfg["voice"]["piper_executable"], "--model", model, "--output_file", str(output)],
                   input=narration, text=True, check=True, timeout=7200)
    _save_meta(folder, {"status": "voice_ready"})
    return output
