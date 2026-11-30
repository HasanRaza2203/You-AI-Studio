from pathlib import Path
import streamlit as st
from studio.config import load_config, save_config
from studio.projects import list_projects, create_project
from studio.pipeline import generate_script, generate_voice, render_video

st.set_page_config(page_title="You-AI-Studio", page_icon="🎬", layout="wide")
st.title("🎬 You-AI-Studio")
st.caption("Local-first documentary and business-story production")
cfg = load_config()
workspace = Path(cfg["workspace"]["root"])
for name in ("projects", "assets", "exports", "logs", "queue"):
    (workspace / name).mkdir(parents=True, exist_ok=True)

page = st.sidebar.radio("Studio", ["Dashboard", "New project", "Projects", "Settings"])
if page == "Dashboard":
    st.metric("Projects", len(list_projects(workspace)))
    st.write("Create a project → draft and review its script → generate narration → add visuals → render → review → optionally publish.")
    st.info("The first build runs locally. Scheduled jobs require your PC and the app to stay on.")
elif page == "New project":
    with st.form("create"):
        title = st.text_input("Documentary title")
        topic = st.text_area("Topic / research brief", height=150)
        language = st.selectbox("Language", ["Hindi", "English", "Kannada", "Arabic"])
        minutes = st.number_input("Target duration (minutes)", 1, 180, 8)
        submit = st.form_submit_button("Create project")
    if submit:
        if title.strip() and topic.strip():
            p = create_project(workspace, title, topic, language, int(minutes))
            st.success(f"Created {p['id']}")
        else: st.error("Enter a title and topic.")
elif page == "Projects":
    projects = list_projects(workspace)
    if not projects: st.info("No projects yet.")
    for p in projects:
        with st.expander(f"{p['title']} · {p['status']}"):
            st.write(p["topic"])
            if st.button("Generate script", key=f"s-{p['id']}"):
                try:
                    with st.spinner("Generating with local Ollama..."): result = generate_script(cfg, workspace, p)
                    st.success(f"Saved: {result}")
                except Exception as e: st.error(str(e))
            if st.button("Generate narration", key=f"v-{p['id']}"):
                try: st.success(f"Saved: {generate_voice(cfg, workspace, p)}")
                except Exception as e: st.error(str(e))
            if st.button("Render video", key=f"r-{p['id']}"):
                try: st.success(f"Rendered: {render_video(cfg, workspace, p)}")
                except Exception as e: st.error(str(e))
            script = workspace / "projects" / p["id"] / "script.md"
            if script.exists(): st.download_button("Download script", script.read_bytes(), f"{p['id']}.md")
elif page == "Settings":
    st.warning("These settings are stored locally and are not committed to Git.")
    model = st.text_input("Ollama model", cfg["ai"]["ollama_model"])
    url = st.text_input("Ollama URL", cfg["ai"]["ollama_url"])
    root = st.text_input("Workspace", cfg["workspace"]["root"])
    piper = st.text_input("Piper executable", cfg["voice"]["piper_executable"])
    voice = st.text_input("Piper ONNX voice model path", cfg["voice"]["piper_model"])
    ffmpeg = st.text_input("FFmpeg executable", cfg["video"]["ffmpeg_executable"])
    if st.button("Save settings"):
        cfg["ai"].update(ollama_model=model, ollama_url=url)
        cfg["workspace"]["root"] = root
        cfg["voice"].update(piper_executable=piper, piper_model=voice)
        cfg["video"]["ffmpeg_executable"] = ffmpeg
        save_config(cfg); st.success("Settings saved.")
