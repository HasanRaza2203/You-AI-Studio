from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config.yaml"
DEFAULT = {
    "app": {"host": "127.0.0.1", "port": 8501},
    "workspace": {"root": "F:/YouTubeAIStudio"},
    "ai": {
        "ollama_url": "http://127.0.0.1:11434",
        "ollama_model": "qwen2.5:1.5b",
        "timeout_seconds": 1800,
    },
    "voice": {
        "piper_executable": "piper",
        "piper_model": "",
        "models": {"Hindi": "", "English": ""},
    },
    "video": {
        "ffmpeg_executable": "ffmpeg",
        "width": 1920,
        "height": 1080,
        "fps": 24,
    },
    "audio": {
        "background_music_file": "",
        "music_volume": 0.12,
    },
    "visuals": {
        "enabled": False,
        "comfyui_url": "http://127.0.0.1:8188",
        "workflow_file": "",
        "prompt_node_id": "",
        "prompt_input_key": "text",
        "timeout_seconds": 1200,
    },
    "youtube": {
        "enabled": False,
        "client_secrets_file": "",
        "privacy_status": "private",
        "auto_upload_queued": False,
    },
    "scheduler": {
        "enabled": False,
        "daily_time": "08:00",
        "timezone": "Asia/Kolkata",
        "max_projects_per_run": 1,
    },
}


def _merge(base, override):
    result = dict(base)
    for key, value in override.items():
        result[key] = (
            _merge(result[key], value)
            if isinstance(value, dict) and isinstance(result.get(key), dict)
            else value
        )
    return result


def load_config():
    if CONFIG_PATH.exists():
        return _merge(DEFAULT, yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {})
    return _merge(DEFAULT, {})


def save_config(config):
    CONFIG_PATH.write_text(
        yaml.safe_dump(config, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
