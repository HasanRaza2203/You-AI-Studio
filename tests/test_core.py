import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from studio.config import _merge, DEFAULT
from studio.projects import create_project, list_projects
from studio.media import create_subtitles, _make_title_card
from studio.production import produce_project


class StudioCoreTests(unittest.TestCase):
    def test_project_creation_and_listing(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = create_project(tmp, "Test Story", "A test topic", "English", 5)
            self.assertEqual(project["status"], "created")
            self.assertEqual(len(list_projects(tmp)), 1)
            self.assertTrue((Path(tmp) / "projects" / project["id"] / "assets").exists())

    def test_subtitle_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = create_project(tmp, "Test Story", "A test topic", "English", 5)
            folder = Path(tmp) / "projects" / project["id"]
            (folder / "scenes.json").write_text(
                json.dumps({
                    "opening_hook": "Hello world",
                    "scenes": [{"narration": "A short scene", "duration_seconds": 10}],
                    "closing": "Goodbye",
                }),
                encoding="utf-8",
            )
            result = create_subtitles(tmp, project)
            self.assertTrue(result.exists())
            self.assertIn("-->", result.read_text(encoding="utf-8"))

    def test_config_merge_keeps_default_voice_models(self):
        merged = _merge(DEFAULT, {"voice": {"piper_model": "custom.onnx"}})
        self.assertIn("Hindi", merged["voice"]["models"])
        self.assertEqual(merged["voice"]["piper_model"], "custom.onnx")

    def test_subtitles_follow_audio_duration(self):
        import wave
        with tempfile.TemporaryDirectory() as tmp:
            project = create_project(tmp, "Timed Story", "Topic", "English", 1)
            folder = Path(tmp) / "projects" / project["id"]
            (folder / "scenes.json").write_text(
                json.dumps({
                    "opening_hook": "Start",
                    "scenes": [{"narration": "A scene with spoken words", "duration_seconds": 60}],
                    "closing": "End",
                }),
                encoding="utf-8",
            )
            with wave.open(str(folder / "narration.wav"), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\x00\x00" * 16000 * 10)
            result = create_subtitles(tmp, project)
            content = result.read_text(encoding="utf-8")
            self.assertIn("00:00:10,", content)

    def test_title_card_fallback_creates_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "card.png"
            _make_title_card(target, "Documentary title", 1280, 720)
            self.assertTrue(target.is_file())
            with Image.open(target) as image:
                self.assertEqual(image.size, (1280, 720))

    def test_one_click_production_marks_review_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = create_project(tmp, "Pipeline test", "Topic", "English", 1)
            output = Path(tmp) / "exports" / "test.mp4"
            cfg = {"visuals": {"enabled": False}}
            with patch("studio.production.generate_script"), \
                 patch("studio.production.generate_voice"), \
                 patch("studio.production.render_video", return_value=output):
                result = produce_project(cfg, tmp, project)
            self.assertEqual(result, output)
            meta = json.loads(
                (Path(tmp) / "projects" / project["id"] / "project.json").read_text(encoding="utf-8")
            )
            self.assertEqual(meta["status"], "rendered_review_required")

    def test_one_click_production_records_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = create_project(tmp, "Pipeline failure", "Topic", "English", 1)
            cfg = {"visuals": {"enabled": False}}
            with patch("studio.production.generate_script", side_effect=RuntimeError("test failure")):
                with self.assertRaises(RuntimeError):
                    produce_project(cfg, tmp, project)
            meta = json.loads(
                (Path(tmp) / "projects" / project["id"] / "project.json").read_text(encoding="utf-8")
            )
            self.assertEqual(meta["status"], "failed")
            self.assertEqual(meta["last_error"], "test failure")


if __name__ == "__main__":
    unittest.main()
