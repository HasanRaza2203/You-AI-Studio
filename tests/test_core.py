import tempfile
import unittest
from pathlib import Path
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
                '{"opening_hook":"Hello world","scenes":[{"narration":"A short scene","duration_seconds":10}],"closing":"Goodbye"}',
                encoding="utf-8")
            result = create_subtitles(tmp, project)
            self.assertTrue(result.exists())
            self.assertIn("-->", result.read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
