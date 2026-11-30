import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from studio.config import _merge, DEFAULT
from studio.projects import create_project, list_projects
from studio.media import create_subtitles, _make_title_card, _video_dimensions
from studio.pipeline import generate_script
from studio.production import produce_project
from studio.scheduler import process_queued_projects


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

    def test_supplied_script_is_preserved_and_split_without_model_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = "First sentence. Second sentence. Third sentence."
            project = create_project(
                tmp, "Script input", "", "English", 1,
                source_script=source,
                character_bible="Main character wears a red jacket.",
            )
            with patch("studio.pipeline.requests.post") as model_call:
                generate_script({}, tmp, project)
            model_call.assert_not_called()
            folder = Path(tmp) / "projects" / project["id"]
            self.assertEqual((folder / "narration.txt").read_text(encoding="utf-8"), source)
            scenes = json.loads((folder / "scenes.json").read_text(encoding="utf-8"))["scenes"]
            self.assertIn("red jacket", scenes[0]["visual_prompt"])

    def test_video_dimensions_support_both_formats(self):
        cfg = {"video": {"width": 1920, "height": 1080}}
        self.assertEqual(_video_dimensions(cfg, {"video_format": "long_form"}), (1920, 1080))
        self.assertEqual(_video_dimensions(cfg, {"video_format": "short_vertical"}), (1080, 1920))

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

    def test_scheduler_auto_uploads_only_after_explicit_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = create_project(tmp, "Queued upload", "Topic", "English", 1)
            folder = Path(tmp) / "projects" / project["id"]
            meta_path = folder / "project.json"
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["status"] = "queued"
            meta_path.write_text(json.dumps(meta), encoding="utf-8")
            token_dir = Path(tmp) / "secrets"
            token_dir.mkdir()
            (token_dir / "youtube_token.json").write_text("{}", encoding="utf-8")
            output = Path(tmp) / "exports" / "video.mp4"
            cfg = {"youtube": {"enabled": True, "auto_upload_queued": True}}
            with patch("studio.scheduler.produce_project", return_value=output), \
                 patch("studio.scheduler.upload_video", return_value="video123") as upload:
                process_queued_projects(cfg, tmp)
            upload.assert_called_once()
            self.assertFalse(upload.call_args.kwargs["allow_interactive"])
            updated = json.loads(meta_path.read_text(encoding="utf-8"))
            self.assertEqual(updated["status"], "uploaded")
            self.assertEqual(updated["youtube_video_id"], "video123")

    def test_scheduler_respects_daily_project_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            older = create_project(tmp, "Older queue item", "Topic", "English", 1)
            newer = create_project(tmp, "Newer queue item", "Topic", "English", 1)
            for project, created_at in ((older, "2026-01-01T00:00:00+00:00"), (newer, "2026-01-02T00:00:00+00:00")):
                path = Path(tmp) / "projects" / project["id"] / "project.json"
                meta = json.loads(path.read_text(encoding="utf-8"))
                meta.update(status="queued", created_at=created_at)
                path.write_text(json.dumps(meta), encoding="utf-8")
            cfg = {"scheduler": {"max_projects_per_run": 1}, "youtube": {"enabled": False}}
            with patch("studio.scheduler.produce_project") as produce:
                process_queued_projects(cfg, tmp)
            self.assertEqual(produce.call_count, 1)
            self.assertEqual(produce.call_args.args[2]["id"], older["id"])

    def test_scheduler_does_not_auto_upload_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = create_project(tmp, "Queued draft", "Topic", "English", 1)
            folder = Path(tmp) / "projects" / project["id"]
            meta_path = folder / "project.json"
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["status"] = "queued"
            meta_path.write_text(json.dumps(meta), encoding="utf-8")
            cfg = {"youtube": {"enabled": True, "auto_upload_queued": False}}
            with patch("studio.scheduler.produce_project", return_value=Path(tmp) / "draft.mp4"), \
                 patch("studio.scheduler.upload_video") as upload:
                process_queued_projects(cfg, tmp)
            upload.assert_not_called()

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
