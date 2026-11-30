from pathlib import Path
import json
import streamlit as st
from studio.config import load_config, save_config
from studio.projects import list_projects, create_project
from studio.pipeline import generate_script, generate_voice
from studio.media import render_video, create_subtitles
from studio.youtube import upload_video
from studio.scheduler import start_scheduler
from studio.comfyui import generate_scene_images

st.set_page_config(page_title="You-AI-Studio", page_icon="🎬", layout="wide")
st.title("🎬 You-AI-Studio")
st.caption("Local-first documentary and business-story production")
cfg = load_config()
workspace = Path(cfg["workspace"]["root"])
for name in ("projects", "assets", "exports", "logs", "queue"):
    (workspace / name).mkdir(parents=True, exist_ok=True)
scheduler = start_scheduler(cfg, workspace)
page = st.sidebar.radio("Studio", ["Dashboard", "New project", "Production", "Settings", "Help"])
projects = list_projects(workspace)

if page == "Dashboard":
    a,b,c = st.columns(3)
    a.metric("Projects", len(projects))
    b.metric("Ollama model", cfg["ai"]["ollama_model"])
    c.metric("Daily scheduler", "Running" if scheduler else "Off")
    st.subheader("Production workflow")
    st.write("Topic → structured script → voiceover → scene visuals → subtitles → video render → human review → optional YouTube upload.")
    st.info("The app and PC must remain on for local AI processing and scheduled jobs.")
    queued = sum(1 for p in projects if p.get("status") == "queued")
    st.metric("Projects waiting in daily queue", queued)
    for p in projects[:5]:
        st.write(f"**{p['title']}** · {p['status']} · {p.get('scene_count', 0)} scenes")

elif page == "New project":
    with st.form("create_project"):
        title = st.text_input("Documentary title")
        topic = st.text_area("Topic / research brief", height=160,
            placeholder="Describe the subject, angle, audience, language, facts you know, and sources you want checked.")
        language = st.selectbox("Narration language", ["Hindi", "English", "Kannada", "Arabic"])
        minutes = st.number_input("Target duration (minutes)", 1, 180, 8)
        submitted = st.form_submit_button("Create project")
    if submitted:
        if title.strip() and topic.strip():
            p = create_project(workspace, title, topic, language, int(minutes))
            st.success(f"Project created: {p['id']}")
        else: st.error("Please enter a title and topic brief.")

elif page == "Production":
    if not projects:
        st.info("Create a project first.")
    else:
        labels = {f"{p['title']} ({p['id']})": p for p in projects}
        p = labels[st.selectbox("Choose project", list(labels))]
        folder = workspace / "projects" / p["id"]
        st.subheader(p["title"])
        st.caption(f"Status: {p['status']} · {p['language']} · Target {p['target_minutes']} minutes")
        if st.button("Add to daily processing queue", disabled=p.get("status") in ("queued","rendered_review_required")):
            meta_path = folder / "project.json"
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["status"] = "queued"
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            st.success("Queued. The daily worker will process it at the configured time.")
            st.rerun()
        col1,col2 = st.columns(2)
        with col1:
            if st.button("1 · Generate structured script", use_container_width=True):
                try:
                    with st.spinner("Generating with local Ollama..."): result = generate_script(cfg, workspace, p)
                    st.success(f"Script saved: {result}"); st.rerun()
                except Exception as e: st.error(str(e))
            if st.button("2 · Generate offline narration", use_container_width=True):
                try:
                    with st.spinner("Piper is generating narration..."): result = generate_voice(cfg, workspace, p)
                    st.success(f"Voiceover saved: {result}"); st.rerun()
                except Exception as e: st.error(str(e))
            if st.button("3 · Build subtitles", use_container_width=True):
                try: st.success(f"Subtitles saved: {create_subtitles(workspace, p)}")
                except Exception as e: st.error(str(e))
            if st.button("4 · Render video", use_container_width=True):
                try:
                    with st.spinner("FFmpeg is assembling the video..."): result = render_video(cfg, workspace, p)
                    st.success(f"Video rendered: {result}"); st.rerun()
                except Exception as e: st.error(str(e))
        with col2:
            st.markdown("**Scene artwork**")
            if st.button("Generate all scene images with ComfyUI", use_container_width=True, disabled=not cfg["visuals"]["enabled"]):
                try:
                    with st.spinner("ComfyUI is generating scene artwork..."):
                        generated = generate_scene_images(cfg, workspace, p)
                    st.success(f"Generated {len(generated)} scene images.")
                    st.rerun()
                except Exception as e: st.error(str(e))
            scene_path = folder / "scenes.json"
            if scene_path.exists():
                scenes = json.loads(scene_path.read_text(encoding="utf-8")).get("scenes", [])
                for i, scene in enumerate(scenes, 1):
                    st.write(f"Scene {i}: {scene.get('title','')}")
                    st.caption(scene.get("visual_prompt", ""))
                    upload = st.file_uploader(f"Image for scene {i}", type=["png","jpg","jpeg","webp"], key=f"asset-{p['id']}-{i}")
                    if upload:
                        asset_dir = folder / "assets"; asset_dir.mkdir(exist_ok=True)
                        ext = Path(upload.name).suffix.lower()
                        (asset_dir / f"scene_{i:03}{ext}").write_bytes(upload.getvalue())
                        st.success(f"Saved image for scene {i}.")
            else: st.info("Generate the script to create scene visual prompts.")
        script_path = folder / "script.md"
        if script_path.exists():
            with st.expander("Review generated script", expanded=True):
                st.markdown(script_path.read_text(encoding="utf-8"))
                st.download_button("Download script", script_path.read_bytes(), f"{p['id']}_script.md")
        video_path = workspace / "exports" / f"{p['id']}.mp4"
        if video_path.exists():
            st.subheader("Rendered video")
            st.video(str(video_path))
            st.download_button("Download MP4", video_path.read_bytes(), video_path.name, mime="video/mp4")
            srt = workspace / "exports" / f"{p['id']}.srt"
            if srt.exists(): st.download_button("Download subtitles", srt.read_bytes(), srt.name)
            st.divider()
            st.subheader("Optional YouTube upload")
            st.warning("Review the full video and confirm media rights before uploading.")
            yt_title = st.text_input("YouTube title", p["title"], max_chars=100)
            yt_description = st.text_area("Description", f"{p['title']}\n\nCreated with You-AI-Studio.")
            visibility = st.selectbox("Visibility", ["private", "unlisted", "public"], index=0)
            confirm = st.checkbox("I reviewed this video and confirm I have rights to all included media.")
            if st.button("Upload this video to YouTube", disabled=not confirm or not cfg["youtube"]["enabled"]):
                try:
                    cfg["youtube"]["privacy_status"] = visibility
                    video_id = upload_video(cfg, video_path, yt_title, yt_description)
                    st.success(f"Upload completed. Video ID: {video_id}")
                except Exception as e: st.error(str(e))

elif page == "Settings":
    st.warning("Settings are stored locally in config.yaml and are excluded from Git.")
    model = st.text_input("Ollama model", cfg["ai"]["ollama_model"])
    ollama_url = st.text_input("Ollama URL", cfg["ai"]["ollama_url"])
    timeout = st.number_input("AI timeout (seconds)", 60, 7200, int(cfg["ai"]["timeout_seconds"]))
    root = st.text_input("Workspace folder", cfg["workspace"]["root"])
    piper = st.text_input("Piper executable", cfg["voice"]["piper_executable"])
    voice = st.text_input("Piper ONNX model path", cfg["voice"]["piper_model"])
    ffmpeg = st.text_input("FFmpeg executable", cfg["video"]["ffmpeg_executable"])
    st.subheader("AI scene artwork (optional ComfyUI)")
    comfy_enabled = st.checkbox("Enable ComfyUI image generation", value=cfg["visuals"]["enabled"])
    comfy_url = st.text_input("ComfyUI URL", cfg["visuals"]["comfyui_url"])
    workflow_file = st.text_input("ComfyUI API workflow JSON path", cfg["visuals"]["workflow_file"])
    prompt_node = st.text_input("Positive prompt node ID", cfg["visuals"]["prompt_node_id"])
    prompt_key = st.text_input("Prompt input field", cfg["visuals"]["prompt_input_key"])
    st.caption("Export a workflow in ComfyUI API format and identify its positive-prompt node and input field.")
    st.subheader("Daily local processing")
    sched_enabled = st.checkbox("Enable daily queue processing", value=cfg["scheduler"]["enabled"])
    sched_time = st.text_input("Daily time (24-hour HH:MM)", cfg["scheduler"]["daily_time"])
    sched_zone = st.text_input("Timezone", cfg["scheduler"]["timezone"])
    st.subheader("YouTube (optional)")
    enabled = st.checkbox("Enable YouTube upload module", value=cfg["youtube"]["enabled"])
    secrets = st.text_input("Google OAuth client secrets JSON path", cfg["youtube"]["client_secrets_file"])
    privacy = st.selectbox("Default visibility", ["private","unlisted","public"], index=["private","unlisted","public"].index(cfg["youtube"]["privacy_status"]))
    if st.button("Save settings"):
        import re
        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", sched_time):
            st.error("Enter daily time as HH:MM, for example 08:30.")
        else:
            cfg["ai"].update(ollama_model=model, ollama_url=ollama_url, timeout_seconds=int(timeout))
            cfg["workspace"]["root"] = root
            cfg["voice"].update(piper_executable=piper, piper_model=voice)
            cfg["video"]["ffmpeg_executable"] = ffmpeg
            cfg["scheduler"].update(enabled=sched_enabled, daily_time=sched_time, timezone=sched_zone)
            cfg["visuals"].update(enabled=comfy_enabled, comfyui_url=comfy_url, workflow_file=workflow_file, prompt_node_id=prompt_node, prompt_input_key=prompt_key)
            cfg["youtube"].update(enabled=enabled, client_secrets_file=secrets, privacy_status=privacy)
            save_config(cfg)
            st.success("Saved. Restart Studio to apply scheduler/timezone changes.")

elif page == "Help":
    st.subheader("First-time setup")
    st.markdown("""
1. Install Python 3.11+, FFmpeg, Ollama, Piper and a compatible Piper ONNX voice model.
2. Run `scripts\setup_windows.bat`, then `scripts\start_windows.bat`.
3. Download a small Ollama model such as `qwen2.5:3b`.
4. Set the Piper ONNX model path in Settings.
5. Create a project and generate its structured script.
6. Verify facts and add an image for each scene.
7. Generate narration, subtitles and the MP4.
8. Preview the entire video before any upload.

Queue processing is local and only handles projects you explicitly queue. It creates a draft for review; it does not automatically publish. This build does not yet include live source-backed research. Optional ComfyUI still-image generation is available after you install and configure a local workflow.
""")
