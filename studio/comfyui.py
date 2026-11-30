from pathlib import Path
import json
import time
import requests

def generate_scene_images(cfg, workspace, project):
    """Run a user-supplied ComfyUI API workflow once for each scene visual prompt."""
    settings = cfg.get("visuals", {})
    if not settings.get("enabled", False):
        raise RuntimeError("Enable ComfyUI in local config first.")
    workflow_path = settings.get("workflow_file", "")
    if not workflow_path or not Path(workflow_path).is_file():
        raise RuntimeError("Set the path to a ComfyUI API-format workflow JSON.")
    node_id = str(settings.get("prompt_node_id", "")).strip()
    input_key = settings.get("prompt_input_key", "text")
    if not node_id:
        raise RuntimeError("Set the ComfyUI positive-prompt node ID in Settings.")
    folder = Path(workspace) / "projects" / project["id"]
    scenes = json.loads((folder / "scenes.json").read_text(encoding="utf-8")).get("scenes", [])
    workflow = json.loads(Path(workflow_path).read_text(encoding="utf-8"))
    base = settings.get("comfyui_url", "http://127.0.0.1:8188").rstrip("/")
    timeout = int(settings.get("timeout_seconds", 1200))
    saved = []
    for index, scene in enumerate(scenes, 1):
        asset_dir = folder / "assets"
        asset_dir.mkdir(exist_ok=True)
        existing_image = next((p for p in (asset_dir / f"scene_{index:03}.png",
                                             asset_dir / f"scene_{index:03}.jpg",
                                             asset_dir / f"scene_{index:03}.jpeg",
                                             asset_dir / f"scene_{index:03}.webp") if p.exists()), None)
        if existing_image:
            saved.append(existing_image)
            continue
        graph = json.loads(json.dumps(workflow))
        if node_id not in graph or "inputs" not in graph[node_id]:
            raise RuntimeError(f"Workflow node {node_id} was not found or has no inputs.")
        graph[node_id]["inputs"][input_key] = scene.get("visual_prompt") or scene.get("title", project["title"])
        response = requests.post(base + "/prompt", json={"prompt": graph}, timeout=60)
        response.raise_for_status()
        prompt_id = response.json().get("prompt_id")
        if not prompt_id: raise RuntimeError("ComfyUI did not return a prompt_id.")
        deadline = time.time() + timeout
        history = None
        while time.time() < deadline:
            check = requests.get(f"{base}/history/{prompt_id}", timeout=30)
            check.raise_for_status()
            payload = check.json()
            history = payload.get(prompt_id)
            if history and history.get("outputs"): break
            time.sleep(2)
        if not history or not history.get("outputs"):
            raise TimeoutError(f"ComfyUI timed out while generating scene {index}.")
        image_info = None
        for output in history["outputs"].values():
            images = output.get("images", [])
            if images:
                image_info = images[0]
                break
        if not image_info: raise RuntimeError(f"No image output found for scene {index}.")
        image_response = requests.get(base + "/view", params=image_info, timeout=120)
        image_response.raise_for_status()
        target = asset_dir / f"scene_{index:03}.png"
        target.write_bytes(image_response.content)
        saved.append(target)
    return saved
