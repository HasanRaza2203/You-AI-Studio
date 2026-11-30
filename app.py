from pathlib import Path
import json
import streamlit as st
from studio.config import load_config, save_config
from studio.projects import list_projects, create_project
from studio.pipeline import generate_script, generate_voice
from studio.media import render_video, create_subtitles
from studio.youtube import upload_video

st.set_page_config(page_title="You-AI-Studio", page_icon="🎬", layout="wide")
st.title("🎬 You-AI-Studio")
st.caption("Local-first documentary and business-story production")
cfg = load_config()
workspace = Path(cfg["workspace"]["root"])
for name in ("projects", "assets", "exports", "logs", "queue"):
    (workspace / name).mkdir(parents=True, exist_ok=True)

page = st.sidebar.radio("Studio", ["Dashboard", "New project", "Production", "Settings", "Help"])
projects = list_projects(workspace)

if page == "Dashboard":
    a,b,c = st.columns(3)
    a.metric("Projects", len(projects))
    b.metric("AI model", cfg["ai"]["ollama_model"])
    c.metric("YouTube upload", "Enabled" if cfg["youtube"]["enabled"] else "Disabled")
    st.subheader("Your production pipeline")
    st.write("Topic → structured script → voiceover → scene visuals → subtitles → video render → human review → optional YouTube upload.")
    st.info("This app runs on your PC. Local rendering and scheduled tasks stop when the PC is off.")
    if projects:
        st.subheader("Recent projects")
        for p in projects[:5]:
            st.write(f"**{p['title']}** · {p['status']} · {p.get('scene_count', 0)} scenes")
    else:
        st.info("Create your first documentary from New project.")

elif page == "New project":
    with st.form("create_project"):
        title = st.text_input("Documentary title")
        topic = st.text_area("Topic / research brief", height=160,
            placeholder="Describe the subject, angle, audience, language, facts you already know, and sources you want checked.")
        language = st.selectbox("Narration language", ["Hindi", "English", "Kannada", "Arabic"])
        minutes = st.number_input("Target duration (minutes)", 1, 180, 8)
        submitted = st.form_submit_button("Create project")
    if submitted:
        if title.strip() and topic.strip():
            p = create_project(workspace, title, topic, language, int(minutes))
            st.success(f"Project created: {p['id']}")
        else:
            st.error("Please enter a title and topic brief.")

elif page == "Production":
    if not projects:
        st.info("Create a project first.")
    else:
        labels = {f"{p['title']} ({p['id']})": p for p in projects}
        selected_label = st.selectbox("Choose project", list(labels))
        p = labels[selected_label]
        folder = workspace / "projects" / p["id"]
        st.subheader(p["title"])
        st.caption(f"Status: {p['status']} · {p['language']} · Target {p['target_minutes']} minutes")
        left,right = st.columns(2)
        with left:
            if st.button("1 · Generate structured script", use_container_width=True):
                try:
                    with st.spinner("Generating with your local Ollama model..."):
                        result = generate_script(cfg, workspace, p)
                    st.success(f"Script saved: {result}")
                    st.rerun()
                except Exception as e: st.error(str(e))
            if st.button("2 · Generate offline narration", use_container_width=True):
                try:
                    with st.spinner("Piper is generating narration..."):
                        result = generate_voice(cfg, workspace, p)
                    st.success(f"Voiceover saved: {result}")
                    st.rerun()
                except Exception as e: st.error(str(e))
            if st.button("3 · Build subtitles", use_container_width=True):
                try: st.success(f"Subtitles saved: {create_subtitles(workspace, p)}")
                except Exception as e: st.error(str(e))
            if st.button("4 · Render video", use_container_width=True):
                try:
                    with st.spinner("FFmpeg is assembling the video. This may take time..."):
                        result = render_video(cfg, workspace, p)
                    st.success(f"Video rendered: {result}")
                    st.rerun()
                except Exception as e: st.error(str(e))
        with right:
            st.markdown("**Scene artwork**")
            scene_data_path = folder / "scenes.json"
            if scene_data_path.exists():
                scene_data = json.loads(scene_data_path.read_text(encoding="utf-8"))
                for i, scene in enumerate(scene_data.get("scenes", []), 1):
                    st.write(f"Scene {i}: {scene.get('title','')}")
                    st.caption(scene.get("visual_prompt", ""))
                    upload = st.file_uploader(f"Add image for scene {i}", type=["png","jpg","jpeg","webp"], key=f"asset-{p['id']}-{i}")
                    if upload is not None:
                        asset_dir = folder / "assets"; asset_dir.mkdir(exist_ok=True)
                        ext = Path(upload.name).suffix.lower()
                        destination = asset_dir / f"scene_{i:03}{ext}"
                        destination.write_bytes(upload.getvalue())
                        st.success(f"Saved {destination.name}")
            else:
                st.info("Generate the script to create scene visual prompts.")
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
            st.warning("Review the full video and all factual claims before uploading. The upload action below sends the video to your connected YouTube channel.")
            yt_title = st.text_input("YouTube title", p["title"], max_chars=100)
            yt_description = st.text_area("Description", f"{p['title']}\n\nCreated with You-AI-Studio.")
            visibility = st.selectbox("Visibility", ["private", "unlisted", "public"], index=0)
            confirm = st.checkbox("I reviewed this video and confirm I have rights to all included media.")
            if st.button("Upload this video to YouTube", disabled=not confirm or not cfg["youtube"]["enabled"]):
                try:
                    cfg["youtube"]["privacy_status"] = visibility
                    video_id = upload_video(cfg, video_path, yt_title, yt_description)
                    st.success(f"Upload completed. YouTube video ID: {video_id}")
                except Exception as e: st.error(str(e))

elif page == "Settings":
    st.warning("Settings are stored in local config.yaml and are excluded from Git.")
    model = st.text_input("Ollama model", cfg["ai"]["ollama_model"])
    ollama_url = st.text_input("Ollama URL", cfg["ai"]["ollama_url"])
    timeout = st.number_input("AI request timeout (seconds)", 60, 7200, int(cfg["ai"]["timeout_seconds"]))
    root = st.text_input("Workspace folder", cfg["workspace"]["root"])
    piper = st.text_input("Piper executable", cfg["voice"]["piper_executable"])
    voice = st.text_input("Piper ONNX model path", cfg["voice"]["piper_model"])
    ffmpeg = st.text_input("FFmpeg executable", cfg["video"]["ffmpeg_executable"])
    st.subheader("YouTube (optional)")
    enabled = st.checkbox("Enable YouTube upload module", value=cfg["youtube"]["enabled"])
    secrets = st.text_input("Google OAuth client secrets JSON path", cfg["youtube"]["client_secrets_file"])
    privacy = st.selectbox("Default visibility", ["private", "unlisted", "public"], index=["private","unlisted","public"].index(cfg["youtube"]["privacy_status"]))
    if st.button("Save settings"):
        cfg["ai"].update(ollama_model=model, ollama_url=ollama_url, timeout_seconds=int(timeout))
        cfg["workspace"]["root"] = root
        cfg["voice"].update(piper_executable=piper, piper_model=voice)
        cfg["video"]["ffmpeg_executable"] = ffmpeg
        cfg["youtube"].update(enabled=enabled, client_secrets_file=secrets, privacy_status=privacy)
        save_config(cfg)
        st.success("Settings saved.")

elif page == "Help":
    st.subheader("First-time setup")
    st.markdown("""
1. Install Python 3.11+, FFmpeg, Ollama, Piper and a compatible Piper voice model.
2. Run the setup batch file, then start the app.
3. Download a small Ollama model such as `qwen2.5:3b`.
4. Set the Piper ONNX voice model path in Settings.
5. Create a project and generate the structured script.
6. Review and verify every factual claim. Add one image per scene using the scene upload controls.
7. Generate narration, build subtitles and render the video.
8. Preview the complete MP4. YouTube publishing is optional and requires Google OAuth setup.

**Current limitations:** the app does not yet conduct live web research or generate images autonomously. Add scene artwork yourself or use a separate image generator and import the results. The first render uses a slow pan/zoom effect on scene images, or a title-card background if an image is missing. Scheduled end-to-end production is not enabled in this build.
""")
