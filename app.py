from pathlib import Path
import json
import shutil
import requests
import streamlit as st

from studio.config import load_config, save_config
from studio.projects import list_projects, create_project
from studio.pipeline import generate_script, generate_voice
from studio.media import render_video, create_subtitles
from studio.production import produce_project
from studio.youtube import upload_video, authorize_youtube
from studio.scheduler import start_scheduler
from studio.comfyui import generate_scene_images

st.set_page_config(page_title="You-AI-Studio", page_icon="🎬", layout="wide")
st.title("🎬 You-AI-Studio")
st.caption("Local-first video production · Designed for Intel i5-10500 / 8 GB RAM / GTX 1650 4 GB")

cfg = load_config()
workspace = Path(cfg["workspace"]["root"]).expanduser()
for name in ("projects", "assets", "exports", "logs", "queue"):
    (workspace / name).mkdir(parents=True, exist_ok=True)

scheduler = start_scheduler(cfg, workspace)
page = st.sidebar.radio("Studio", ["Dashboard", "New project", "Production", "Settings", "Help"])
projects = list_projects(workspace)


def runtime_status():
    try:
        response = requests.get(cfg["ai"]["ollama_url"].rstrip("/") + "/api/tags", timeout=3)
        response.raise_for_status()
        ollama = True
    except Exception:
        ollama = False
    ffmpeg = Path(cfg["video"]["ffmpeg_executable"]).is_file() or bool(
        shutil.which(cfg["video"]["ffmpeg_executable"])
    )
    piper = Path(cfg["voice"]["piper_executable"]).is_file() or bool(
        shutil.which(cfg["voice"]["piper_executable"])
    )
    return ollama, ffmpeg, piper


if page == "Dashboard":
    ollama_ok, ffmpeg_ok, piper_ok = runtime_status()
    st.subheader("Local system check")
    c1, c2, c3 = st.columns(3)
    c1.metric("Ollama", "Ready" if ollama_ok else "Not running")
    c2.metric("FFmpeg", "Ready" if ffmpeg_ok else "Missing")
    c3.metric("Piper", "Ready" if piper_ok else "Missing")
    a, b, c = st.columns(3)
    a.metric("Projects", len(projects))
    b.metric("AI model", cfg["ai"]["ollama_model"])
    c.metric("Daily queue", "Enabled" if scheduler else "Off")
    st.subheader("Production workflow")
    st.write("Create project → local script → offline narration → scene artwork/title cards → subtitles → MP4 → review → optional YouTube upload.")
    st.info("The first install needs internet to download local tools and models. Production runs on this PC. Keep the Studio open and the PC awake for daily scheduled jobs.")
    if not ollama_ok:
        st.warning("Start Ollama or run INSTALL.bat again. The local script generator needs Ollama.")
    if not ffmpeg_ok:
        st.warning("FFmpeg is missing. Run INSTALL.bat again.")
    if not piper_ok:
        st.warning("Piper is missing. Run INSTALL.bat again.")
    st.caption(f"Workspace: {workspace}")
    for project in projects[:8]:
        st.write(f"**{project['title']}** · {project.get('status', 'created')} · {project.get('scene_count', 0)} scenes")


elif page == "New project":
    with st.form("create_project"):
        title = st.text_input("Video title")
        topic = st.text_area(
            "Topic / research brief (optional when supplying a script)",
            height=120,
            placeholder="Describe the subject, story angle, audience and key points.",
        )
        source_script = st.text_area(
            "Your own script / narration (optional)",
            height=180,
            placeholder="Paste your Hindi or English narration here. The studio will preserve your words and split them into scenes.",
        )
        character_bible = st.text_area(
            "Recurring character descriptions (optional)",
            height=100,
            placeholder="Example: Aarav, 28, short black hair, blue jacket, same face and clothing in every scene.",
        )
        language = st.selectbox("Narration language", ["Hindi", "English"])
        format_label = st.selectbox("Video format", ["Long-form landscape (16:9)", "Shorts / Reels vertical (9:16)"])
        video_format = "short_vertical" if format_label.startswith("Shorts") else "long_form"
        minutes = st.number_input("Target duration (minutes)", min_value=1, value=8)
        submitted = st.form_submit_button("Create project")
    if submitted:
        if title.strip() and (topic.strip() or source_script.strip()):
            project = create_project(
                workspace, title, topic, language, int(minutes),
                source_script=source_script,
                character_bible=character_bible,
                video_format=video_format,
            )
            st.success(f"Created: {project['id']}")
            st.info("Supplied narration is preserved and split into scenes. For topic-only projects, the small local model may produce less narration than the target; review the estimate before rendering.")
            st.rerun()
        else:
            st.error("Enter a title and either a topic brief or a source script.")


elif page == "Production":
    if not projects:
        st.info("Create your first project.")
    else:
        labels = {f"{p['title']} ({p['id']})": p for p in projects}
        project = labels[st.selectbox("Choose project", list(labels))]
        folder = workspace / "projects" / project["id"]
        st.subheader(project["title"])
        st.caption(
            f"Status: {project.get('status', 'created')} · {project['language']} · "
            f"Target {project['target_minutes']} minutes · "
            f"{'9:16 vertical' if project.get('video_format') == 'short_vertical' else '16:9 landscape'}"
        )
        progress_path = folder / "render_progress.json"
        if progress_path.is_file():
            progress = json.loads(progress_path.read_text(encoding="utf-8"))
            st.info(
                f"Saved render checkpoint: {progress.get('completed_segments', 0)} of "
                f"{progress.get('total_segments', 0)} scenes completed. Retry production to resume."
            )
        if project.get("youtube_url"):
            st.success(f"Uploaded: {project['youtube_url']}")
        if project.get("estimated_script_minutes") is not None:
            estimate = float(project["estimated_script_minutes"])
            st.caption(
                f"Current script estimate: about {estimate} minutes "
                f"({project.get('narration_word_count', 0)} words at 130 words/minute)."
            )
            if estimate < float(project["target_minutes"]) * 0.7:
                st.warning("The generated script is much shorter than the target. Expand and review the script before rendering.")

        left, right = st.columns(2)
        with left:
            if st.button("🎬 Generate complete video draft", type="primary", use_container_width=True):
                try:
                    with st.spinner("Running local AI script, offline voice and FFmpeg rendering. This may take a while..."):
                        result = produce_project(cfg, workspace, project)
                    st.success(f"Draft rendered: {result}")
                    st.rerun()
                except Exception as error:
                    st.error(str(error))

            if st.button("Add to daily processing queue", use_container_width=True,
                         disabled=project.get("status") in ("queued", "rendered_review_required")):
                meta_path = folder / "project.json"
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                meta["status"] = "queued"
                meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
                st.success("Queued for the next scheduled run.")
                st.rerun()

            if st.button("Generate / regenerate script", use_container_width=True):
                try:
                    with st.spinner("Generating with local Ollama..."):
                        result = generate_script(cfg, workspace, project)
                    st.success(f"Saved: {result}")
                    st.rerun()
                except Exception as error:
                    st.error(str(error))

            if st.button("Generate / regenerate voice", use_container_width=True):
                try:
                    with st.spinner("Generating offline narration..."):
                        result = generate_voice(cfg, workspace, project)
                    st.success(f"Saved: {result}")
                    st.rerun()
                except Exception as error:
                    st.error(str(error))

            if st.button("Render / regenerate video", use_container_width=True):
                try:
                    with st.spinner("FFmpeg is rendering the video..."):
                        result = render_video(cfg, workspace, project)
                    st.success(f"Saved: {result}")
                    st.rerun()
                except Exception as error:
                    st.error(str(error))

        with right:
            st.markdown("**Scene artwork**")
            if st.button(
                "Generate scene images with ComfyUI",
                use_container_width=True,
                disabled=not cfg["visuals"]["enabled"],
            ):
                try:
                    with st.spinner("ComfyUI is generating still images..."):
                        generated = generate_scene_images(cfg, workspace, project)
                    for extension in ("mp4", "srt"):
                        stale = workspace / "exports" / f"{project['id']}.{extension}"
                        if stale.exists():
                            stale.unlink()
                    st.success(f"Generated {len(generated)} images.")
                    st.rerun()
                except Exception as error:
                    st.error(str(error))

            scenes_path = folder / "scenes.json"
            if scenes_path.is_file():
                scenes = json.loads(scenes_path.read_text(encoding="utf-8")).get("scenes", [])
                for index, scene in enumerate(scenes, 1):
                    st.write(f"**Scene {index}: {scene.get('title', '')}**")
                    st.caption(scene.get("visual_prompt", ""))
                    uploaded = st.file_uploader(
                        f"Upload image for scene {index}",
                        type=["png", "jpg", "jpeg", "webp"],
                        key=f"asset-{project['id']}-{index}",
                    )
                    if uploaded and st.button(f"Save image for scene {index}", key=f"save-asset-{project['id']}-{index}"):
                        asset_dir = folder / "assets"
                        asset_dir.mkdir(exist_ok=True)
                        extension = Path(uploaded.name).suffix.lower()
                        for previous_asset in asset_dir.glob(f"scene_{index:03}.*"):
                            previous_asset.unlink()
                        (asset_dir / f"scene_{index:03}{extension}").write_bytes(uploaded.getvalue())
                        for output_extension in ("mp4", "srt"):
                            stale = workspace / "exports" / f"{project['id']}.{output_extension}"
                            if stale.exists():
                                stale.unlink()
                        st.success(f"Saved image for scene {index}.")
                        st.rerun()
            else:
                st.info("Generate the script to create scene visual prompts.")

        script_path = folder / "script.md"
        if script_path.is_file():
            with st.expander("Review generated script", expanded=False):
                script_text = script_path.read_text(encoding="utf-8")
                st.markdown(script_text)
                st.download_button("Download script", script_text, f"{project['id']}_script.md")

        video_path = workspace / "exports" / f"{project['id']}.mp4"
        if video_path.is_file():
            st.subheader("Rendered video")
            st.video(str(video_path))
            st.download_button("Download MP4", video_path.read_bytes(), video_path.name, mime="video/mp4")
            subtitle_path = workspace / "exports" / f"{project['id']}.srt"
            if subtitle_path.is_file():
                st.download_button("Download subtitles", subtitle_path.read_bytes(), subtitle_path.name)
            st.divider()
            st.subheader("Optional YouTube upload")
            st.warning("Review the complete video and confirm media rights before uploading.")
            yt_title = st.text_input("YouTube title", project["title"], max_chars=100)
            yt_description = st.text_area("Description", f"{project['title']}\n\nCreated with You-AI-Studio.")
            visibility = st.selectbox("Visibility", ["private", "unlisted", "public"], index=0)
            confirmed = st.checkbox("I reviewed this video and confirm I have rights to all included media.")
            if st.button("Upload this video to YouTube", disabled=not confirmed or not cfg["youtube"]["enabled"]):
                try:
                    cfg["youtube"]["privacy_status"] = visibility
                    video_id = upload_video(cfg, video_path, yt_title, yt_description)
                    meta_path = folder / "project.json"
                    meta = json.loads(meta_path.read_text(encoding="utf-8"))
                    meta.update(
                        status="uploaded",
                        youtube_video_id=video_id,
                        youtube_url=f"https://www.youtube.com/watch?v={video_id}",
                    )
                    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
                    st.success(f"Upload completed: https://www.youtube.com/watch?v={video_id}")
                except Exception as error:
                    st.error(str(error))


elif page == "Settings":
    st.warning("Settings are stored locally in config.yaml. Credentials and project data are not committed to Git.")
    model = st.text_input("Ollama model", cfg["ai"]["ollama_model"])
    ollama_url = st.text_input("Ollama URL", cfg["ai"]["ollama_url"])
    timeout = st.number_input("AI timeout (seconds)", 60, 7200, int(cfg["ai"]["timeout_seconds"]))
    root = st.text_input("Workspace folder", str(cfg["workspace"]["root"]))
    piper = st.text_input("Piper executable", cfg["voice"]["piper_executable"])
    hindi_voice = st.text_input("Hindi Piper ONNX model", cfg["voice"].get("models", {}).get("Hindi", ""))
    english_voice = st.text_input("English Piper ONNX model", cfg["voice"].get("models", {}).get("English", ""))
    ffmpeg = st.text_input("FFmpeg executable", cfg["video"]["ffmpeg_executable"])
    st.subheader("Optional background music")
    music_file = st.text_input(
        "Local music file (use music you have rights to)",
        cfg.get("audio", {}).get("background_music_file", ""),
    )
    music_volume = st.slider(
        "Background music volume",
        min_value=0.0,
        max_value=0.5,
        step=0.01,
        value=float(cfg.get("audio", {}).get("music_volume", 0.12)),
    )

    st.subheader("Optional ComfyUI still-image generation")
    comfy_enabled = st.checkbox("Enable ComfyUI", value=cfg["visuals"]["enabled"])
    comfy_url = st.text_input("ComfyUI URL", cfg["visuals"]["comfyui_url"])
    workflow_file = st.text_input("ComfyUI API workflow JSON", cfg["visuals"]["workflow_file"])
    prompt_node = st.text_input("Positive prompt node ID", cfg["visuals"]["prompt_node_id"])
    prompt_key = st.text_input("Prompt input field", cfg["visuals"]["prompt_input_key"])
    st.caption("ComfyUI is not installed by the one-click installer. On a 4 GB GPU it may be slow or fail; default rendering uses title cards and any images you upload.")

    st.subheader("Daily local queue")
    scheduler_enabled = st.checkbox("Enable daily processing", value=cfg["scheduler"]["enabled"])
    daily_time = st.text_input("Daily time (HH:MM)", cfg["scheduler"]["daily_time"])
    timezone = st.text_input("Timezone", cfg["scheduler"]["timezone"])
    daily_limit = st.number_input(
        "Maximum queued projects per scheduled run",
        min_value=1,
        max_value=10,
        value=int(cfg["scheduler"].get("max_projects_per_run", 1)),
    )

    st.subheader("Optional YouTube")
    youtube_enabled = st.checkbox("Enable YouTube upload", value=cfg["youtube"]["enabled"])
    client_secrets = st.text_input("Google OAuth client secrets JSON path", cfg["youtube"]["client_secrets_file"])
    privacy = st.selectbox(
        "Default visibility",
        ["private", "unlisted", "public"],
        index=["private", "unlisted", "public"].index(cfg["youtube"]["privacy_status"]),
    )
    auto_upload = st.checkbox(
        "Automatically upload queued projects after rendering",
        value=cfg["youtube"].get("auto_upload_queued", False),
        disabled=not youtube_enabled,
    )
    if auto_upload:
        st.warning("Queued videos will be uploaded automatically using the selected visibility. Authorize YouTube first and only queue content you have checked and have rights to publish.")

    if st.button("Save settings"):
        import re
        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", daily_time):
            st.error("Enter time in 24-hour HH:MM format, for example 08:30.")
        else:
            cfg["ai"].update(ollama_model=model, ollama_url=ollama_url, timeout_seconds=int(timeout))
            cfg["workspace"]["root"] = root
            cfg["voice"]["piper_executable"] = piper
            cfg["voice"]["models"] = {"Hindi": hindi_voice, "English": english_voice}
            cfg["voice"]["piper_model"] = hindi_voice
            cfg["video"]["ffmpeg_executable"] = ffmpeg
            cfg.setdefault("audio", {}).update(
                background_music_file=music_file,
                music_volume=float(music_volume),
            )
            cfg["scheduler"].update(
                enabled=scheduler_enabled,
                daily_time=daily_time,
                timezone=timezone,
                max_projects_per_run=int(daily_limit),
            )
            cfg["visuals"].update(
                enabled=comfy_enabled,
                comfyui_url=comfy_url,
                workflow_file=workflow_file,
                prompt_node_id=prompt_node,
                prompt_input_key=prompt_key,
            )
            cfg["youtube"].update(
                enabled=youtube_enabled,
                client_secrets_file=client_secrets,
                privacy_status=privacy,
                auto_upload_queued=bool(auto_upload and youtube_enabled),
            )
            save_config(cfg)
            st.success("Settings saved. Restart Studio to apply scheduler and workspace changes.")

    if st.button("Save settings and authorize YouTube"):
        try:
            cfg["workspace"]["root"] = root
            cfg["youtube"].update(
                enabled=True,
                client_secrets_file=client_secrets,
                privacy_status=privacy,
                auto_upload_queued=bool(auto_upload),
            )
            save_config(cfg)
            token_file = authorize_youtube(cfg, Path(root).expanduser())
            st.success(f"YouTube authorization saved locally: {token_file}")
        except Exception as error:
            st.error(str(error))


elif page == "Help":
    st.subheader("How it works")
    st.markdown(
        """
1. Create a Hindi or English project and choose landscape 16:9 or vertical 9:16.
2. Enter a topic for local script writing, or paste your own narration to preserve it exactly.
3. Add recurring-character descriptions if the story uses the same characters in multiple scenes.
4. Click **Generate complete video draft**.
5. Piper creates offline narration, and FFmpeg assembles your scene images/title cards, motion, subtitles and optional local music into an MP4.
6. Review the script, factual claims, video and media rights before publishing.

The first install needs internet to download software and models. Afterward, the main production pipeline runs locally. Supplied scripts can be very long: offline narration is synthesized in chunks and rendering is checkpointed by scene so interrupted jobs can resume. There is no fixed total video-duration cap, but storage, runtime and hardware are finite. This is not generative text-to-video: the GTX 1650 4 GB and 8 GB RAM profile uses still images and simple camera motion. ComfyUI still-image generation is optional and requires separate setup. Live web research and autonomous topic discovery are not included.

For daily automation, enable the local scheduler and queue projects. The PC must remain awake and Studio must remain running. If you also enable YouTube and authorize it once in Settings, you may opt into automatic uploading of queued projects using your chosen privacy setting.
        """
    )
