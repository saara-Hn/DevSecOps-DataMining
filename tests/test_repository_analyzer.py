import tempfile
import unittest
from pathlib import Path

from analysis.repository_analyzer import analyze_repository, extract_functions
from tests.helpers import SAFE, VULNERABLE


class TestRepositoryAnalyzer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())

    def test_extracts_each_function(self):
        self.write("a.c", "#include <stdio.h>\n" + SAFE + "\n" + VULNERABLE)
        scan = analyze_repository(self.root)
        self.assertEqual([f.name for f in scan.functions], ["add", "f"])
        self.assertNotIn("#include", scan.functions[0].code)
        self.assertTrue(scan.functions[1].code.startswith("void f"))

    def test_functions_on_one_line_are_merged_once(self):
        functions, _ = extract_functions(
            "int a(){return 1;} int b(){return 2;}\n", "a.c"
        )
        self.assertEqual(len(functions), 1)
        self.assertIn("b()", functions[0].code)

    def test_dangerous_calls_ignore_comments_and_strings(self):
        functions, _ = extract_functions(
            'void g()\n{\n    /* strcpy(a, b) */\n    puts("gets(x)");\n}\n' + VULNERABLE,
            "a.c",
        )
        self.assertEqual([f.dangerous_calls for f in functions], [[], ["strcpy"]])

    def test_ignored_directories(self):
        for folder in (".venv", "env", "build", ".git"):
            self.write(f"{folder}/x.c", SAFE)
        self.write("a.c", SAFE)
        self.assertEqual(analyze_repository(self.root).files_found, 1)

    def test_unsupported_languages_are_reported_not_scored(self):
        self.write("m.py", "def f(): pass\n")
        scan = analyze_repository(self.root)
        self.assertEqual(scan.unsupported_files, ["m.py"])
        self.assertEqual(scan.functions, [])

    def test_corrupt_files_are_errors(self):
        self.write("bin.c", b"int f(\x00\x01{{{")
        self.write("bad.c", "int f( {{{{ ")
        self.assertEqual(len(analyze_repository(self.root).errors), 2)

    def test_header_without_function_is_not_an_error(self):
        self.write("a.h", "#define X 1\nint f(int);\n")
        scan = analyze_repository(self.root)
        self.assertEqual(scan.errors, [])
        self.assertEqual(scan.files_without_functions, ["a.h"])

    def test_missing_repository(self):
        with self.assertRaises(ValueError):
            analyze_repository(self.root / "absent")


if __name__ == "__main__":
    unittest.main()
