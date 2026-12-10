import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]


class WheelCheckCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.readme = self.directory / "README.md"
        self.wheel = self.directory / "toy-1-py3-none-any.whl"

    def pack(self, files):
        with ZipFile(self.wheel, "w") as archive:
            archive.writestr("toy-1.dist-info/WHEEL", "Wheel-Version: 1.0\n")
            for name in files:
                archive.writestr(name, "# fixture\n")

    def run_checker(self, markdown, code, packages=("toy",)):
        self.readme.write_text(markdown, encoding="utf-8")
        args = [sys.executable, "-m", "readme_wheel_check", "--wheel", str(self.wheel),
                "--readme", str(self.readme)]
        for name in packages:
            args.extend(["--package", name])
        result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_positive_package_entry_and_duplicates_with_line_numbers(self):
        self.pack(["toy/cli.py", "toy/__main__.py"])
        report = self.run_checker("Use `python -m toy.cli`.\n~~~bash\n$ python3 -m toy\n"
                                  "python -m toy.cli --format=json\n~~~", 0)
        self.assertEqual([(f["line"], f["path"]) for f in report["findings"]],
                         [(1, "toy/cli.py"), (3, "toy/__main__.py"), (4, "toy/cli.py")])

    def test_missing_and_present_reported_together(self):
        self.pack(["toy/a.py", "toy/b/__init__.py"])
        result = self.run_checker("`python -m toy.a` and `python -m toy.b`", 1)
        self.assertEqual(result["counts"], {"present": 1, "missing": 1, "unknown": 0})
        self.assertIsNone(result["findings"][1]["path"])

    def test_ignore_prose_comments_non_shell_fences_and_other_packages(self):
        self.pack([])
        doc = ("python -m toy.in_prose\n<!--\n`python -m toy.hidden`\n-->\n"
               "```python\npython -m toy.not_shell\n```\n```sh\n# python -m toy.example\n"
               "python -m other.tool\npython -m toy_example\n```")
        self.assertEqual(self.run_checker(doc, 3)["findings"], [])

    def test_data_scheme_and_two_owners(self):
        self.pack(["toy-1.data/purelib/toy/command.py", "toy-1.data/platlib/extra/__main__.py"])
        result = self.run_checker("`python -m toy.command` / `py -m extra`", 0, ("toy","extra"))
        self.assertEqual(result["counts"]["present"], 2)
        self.assertTrue(result["findings"][0]["path"].startswith("toy-1.data/purelib/"))

    def test_other_data_and_dist_info_do_not_supply_python_modules(self):
        self.pack(["toy-1.data/scripts/toy/example.py", "toy-1.dist-info/toy/example.py"])
        self.assertEqual(self.run_checker("`python -m toy.example`", 1)["counts"]["missing"], 1)

    def test_uncertain_native_format(self):
        self.pack(["toy/compiled.cpython-313-x86_64-linux-gnu.so"])
        item = self.run_checker("`python -m toy.compiled`", 3)["findings"][0]
        self.assertEqual(item["status"], "unknown")

    def test_pth_can_change_search_paths(self):
        self.pack(["editable.pth"])
        self.assertEqual(self.run_checker("`python -m toy`", 3)["counts"]["unknown"], 1)

    def test_package_shadowing_namespace_or_module_does_not_report_false_green(self):
        self.pack(["toy/sub.py", "toy/sub/__main__.py", "toy/shadow.py", "toy/shadow/child.py"])
        result = self.run_checker("`python -m toy.shadow.child`", 3)
        self.assertEqual(result["counts"]["unknown"], 1)

    def test_does_not_execute_readme_or_wheel(self):
        marker = self.directory / "executed"
        self.pack([])
        with ZipFile(self.wheel, "a") as archive:
            archive.writestr("toy/cli.py", f"open({str(marker)!r}, 'w').close()")
        self.run_checker(f"```shell\npython -m toy.cli && echo SHOULD_NOT_RUN > \"{marker}\"\n```", 0)
        self.assertFalse(marker.exists())

    def test_invalid_input(self):
        self.wheel.write_bytes(b"not a zip archive")
        self.assertIn("error", self.run_checker("`python -m toy`", 2))
        with ZipFile(self.wheel, "w") as archive:
            archive.writestr("toy.py", "print(0)")
        self.assertIn("error", self.run_checker("`python -m toy`", 2))


if __name__ == "__main__":
    unittest.main()
