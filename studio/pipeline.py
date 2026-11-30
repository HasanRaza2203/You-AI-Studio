from pathlib import Path
import json, subprocess, requests

def generate_script(cfg, workspace, project):
    prompt = f"""Write a documentary script in {project['language']}.
Title: {project['title']}
Research brief: {project['topic']}
Target length: {project['target_minutes']} minutes.
Return Markdown with a hook, scene-by-scene narration, suggested visuals, on-screen text,
approximate scene durations, and a closing. Do not invent dates, quotes, sources or numbers.
Mark uncertain claims [VERIFY]. Separate facts from interpretation."""
    url = cfg["ai"]["ollama_url"].rstrip("/") + "/api/generate"
    res = requests.post(url, json={"model": cfg["ai"]["ollama_model"], "prompt": prompt,
                                   "stream": False, "options": {"temperature": 0.6}},
                        timeout=cfg["ai"]["timeout_seconds"])
    res.raise_for_status()
    script = res.json().get("response", "").strip()
    if not script: raise RuntimeError("The local model returned an empty script.")
    folder = Path(workspace) / "projects" / project["id"]
    (folder / "script.md").write_text(script, encoding="utf-8")
    meta_path = folder / "project.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")); meta["status"] = "script_ready"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return folder / "script.md"

def generate_voice(cfg, workspace, project):
    folder = Path(workspace) / "projects" / project["id"]
    script = folder / "script.md"
    if not script.exists(): raise RuntimeError("Generate the script first.")
    model = cfg["voice"].get("piper_model", "")
    if not model or not Path(model).is_file(): raise RuntimeError("Set a valid Piper .onnx voice model in config.yaml.")
    lines = [x.strip() for x in script.read_text(encoding="utf-8").splitlines()
             if x.strip() and not x.lstrip().startswith("#")]
    narration = "\n".join(lines)
    (folder / "narration.txt").write_text(narration, encoding="utf-8")
    out = folder / "narration.wav"
    subprocess.run([cfg["voice"]["piper_executable"], "--model", model, "--output_file", str(out)],
                   input=narration, text=True, check=True, timeout=3600)
    return out

def render_video(cfg, workspace, project):
    folder = Path(workspace) / "projects" / project["id"]
    audio = folder / "narration.wav"
    if not audio.exists(): raise RuntimeError("Generate narration first.")
    out_dir = Path(workspace) / "exports"; out_dir.mkdir(parents=True, exist_ok=True)
    output = out_dir / f"{project['id']}.mp4"
    v = cfg["video"]
    command = [cfg["video"]["ffmpeg_executable"], "-y", "-f", "lavfi", "-i",
               f"color=c=0x101820:s={v['width']}x{v['height']}:r={v['fps']}",
               "-i", str(audio), "-c:v", "libx264", "-preset", "veryfast",
               "-c:a", "aac", "-b:a", "192k", "-shortest", "-pix_fmt", "yuv420p", str(output)]
    subprocess.run(command, check=True, timeout=7200)
    return output
