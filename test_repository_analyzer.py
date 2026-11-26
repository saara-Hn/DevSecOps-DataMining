
import json
import tempfile
import unittest
from pathlib import Path

from repository_analyzer import analyze_repository


class TestRepositoryAnalyzer(unittest.TestCase):

    def test_analyzes_python_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            (root / "main.py").write_text(
                "def hello():\n"
                "    return 'Hello'\n",
                encoding="utf-8",
            )

            (root / "utils.py").write_text(
                "def add(a, b):\n"
                "    return a + b\n",
                encoding="utf-8",
            )

            report = analyze_repository(root)

            self.assertEqual(report["files_found"], 2)
            self.assertEqual(len(report["files"]), 2)
            self.assertIn("metrics_tool", report)

    def test_ignores_venv_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            venv_dir = root / ".venv"
            venv_dir.mkdir()

            (venv_dir / "ignored.py").write_text(
                "def ignored():\n"
                "    pass\n",
                encoding="utf-8",
            )

            (root / "main.py").write_text(
                "def main():\n"
                "    pass\n",
                encoding="utf-8",
            )

            report = analyze_repository(root)

            self.assertEqual(report["files_found"], 1)
            self.assertEqual(report["files"][0]["file"], "main.py")

    def test_report_is_json_serializable(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            (root / "main.py").write_text(
                "def main():\n"
                "    return 1\n",
                encoding="utf-8",
            )

            report = analyze_repository(root)
            serialized = json.dumps(report, ensure_ascii=False)

            self.assertIsInstance(serialized, str)


if __name__ == "__main__":
    unittest.main(verbosity=2)
