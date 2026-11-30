from pathlib import Path
import json
import os
import sys
import tempfile
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio.projects import create_project
from studio.pipeline import generate_voice
from studio.media import render_video


def main():
    model = "qwen2.5:1.5b"
    base = os.environ.get("STUDIO_OLLAMA_URL", "http://127.0.0.1:11434")
    response = requests.post(
        base.rstrip("/") + "/api/generate",
        json={
            "model": model,
            "prompt": 'Return only this JSON object: {"ok": true}',
            "stream": False,
            "format": "json",
            "options": {"num_ctx": 1024, "num_predict": 64},
        },
        timeout=180,
    )
    response.raise_for_status()
    payload = json.loads(response.json().get("response", ""))
    if payload.get("ok") is not True:
        raise RuntimeError("The installed Ollama model failed its inference check.")
    print("PASS: Ollama local inference")

    hindi_model = Path(os.environ["STUDIO_HINDI_MODEL"])
    english_model = Path(os.environ["STUDIO_ENGLISH_MODEL"])
    piper = os.environ["STUDIO_PIPER_EXE"]
    ffmpeg = os.environ["STUDIO_FFMPEG"]

    with tempfile.TemporaryDirectory(prefix="you-ai-studio-smoke-") as temp:
        root = Path(temp)
        for language, model_path, phrase in (
            ("Hindi", hindi_model, "नमस्ते, यह स्थानीय आवाज़ परीक्षण है।"),
            ("English", english_model, "Hello, this is a local voice test."),
        ):
            if not model_path.is_file() or not Path(str(model_path) + ".json").is_file():
                raise RuntimeError(f"The {language} Piper voice files are incomplete.")
            project = create_project(
                root,
                f"Installer voice check {language}",
                "Local installer validation",
                language,
                1,
            )
            folder = root / "projects" / project["id"]
            (folder / "narration.txt").write_text(phrase, encoding="utf-8")
            cfg = {
                "voice": {
                    "piper_executable": piper,
                    "piper_model": str(hindi_model),
                    "models": {"Hindi": str(hindi_model), "English": str(english_model)},
                }
            }
            audio = generate_voice(cfg, root, project)
            if not audio.is_file() or audio.stat().st_size <= 44:
                raise RuntimeError(f"The {language} Piper voice did not create valid audio.")
            print(f"PASS: Piper {language} voice")

            if language == "English":
                (folder / "scenes.json").write_text(
                    json.dumps({
                        "opening_hook": "Installer smoke test",
                        "scenes": [{
                            "title": "Local video test",
                            "narration": phrase,
                            "visual_prompt": "A simple title card",
                            "duration_seconds": 5,
                        }],
                        "closing": "Test complete",
                    }, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                video_cfg = {
                    "video": {
                        "ffmpeg_executable": ffmpeg,
                        "width": 640,
                        "height": 360,
                        "fps": 12,
                    }
                }
                video = render_video(video_cfg, root, project)
                if not video.is_file() or video.stat().st_size == 0:
                    raise RuntimeError("FFmpeg did not create the installer test video.")
                print("PASS: FFmpeg MP4 + subtitle render")

    print("All local runtime smoke tests passed.")


if __name__ == "__main__":
    main()
