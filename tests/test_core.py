import json
import tempfile
import unittest
from pathlib import Path
from studio.config import _merge, DEFAULT
from studio.projects import create_project, list_projects
from studio.media import create_subtitles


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


if __name__ == "__main__":
    unittest.main()
