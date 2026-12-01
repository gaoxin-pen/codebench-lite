import json
import tempfile
import unittest
from pathlib import Path

from codebench.evaluate import parse_unittest
from codebench.prompting import extract_files
from codebench.report import build_site
from codebench.tasks import load_tasks, taskset_digest, validate_task

ROOT = Path(__file__).resolve().parent.parent


class ExtractFilesTest(unittest.TestCase):
    def test_headers_and_fences(self):
        text = "Here you go.\n\n### FILE: a.py\n```python\nx = 1\n```\n\n### FILE: pkg/b.py\n```\ny = 2\n```\n"
        files, ignored = extract_files(text, ("a.py", "pkg/b.py"))
        self.assertEqual(files, {"a.py": "x = 1\n", "pkg/b.py": "y = 2\n"})
        self.assertEqual(ignored, [])

    def test_non_editable_and_unsafe_paths_are_ignored(self):
        text = "### FILE: tests/test_x.py\n```\nhack\n```\n### FILE: ../evil.py\n```\nhack\n```\n### FILE: ./a.py\n```\nok\n```\n"
        files, ignored = extract_files(text, ("a.py",))
        self.assertEqual(files, {"a.py": "ok\n"})
        self.assertEqual(ignored, ["tests/test_x.py", "../evil.py"])

    def test_single_file_fallback_takes_longest_block(self):
        text = "```\nshort\n```\nthen\n```python\ndef f():\n    return 1\n```"
        files, _ = extract_files(text, ("m.py",))
        self.assertEqual(files, {"m.py": "def f():\n    return 1\n"})

    def test_no_code(self):
        self.assertEqual(extract_files("I cannot do that.", ("m.py",)), ({}, []))

    def test_inner_backticks_inside_code(self):
        text = "### FILE: m.py\n```python\ns = '```'\nt = 2\n```\n"
        files, _ = extract_files(text, ("m.py",))
        self.assertEqual(files["m.py"], "s = '```'\nt = 2\n")


class ParseUnittestTest(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(parse_unittest("...\n----\nRan 3 tests in 0.001s\n\nOK\n", 0), ("pass", 3, 3))

    def test_failed(self):
        err = "Ran 5 tests in 0.010s\n\nFAILED (failures=1, errors=1)\n"
        self.assertEqual(parse_unittest(err, 1), ("fail", 5, 3))

    def test_last_summary_wins(self):
        err = "Ran 9 tests in 0.000s\n\nOK\n...\nRan 4 tests in 0.002s\n\nFAILED (failures=4)\n"
        self.assertEqual(parse_unittest(err, 1), ("fail", 4, 0))

    def test_nonzero_exit_is_not_a_pass(self):
        self.assertEqual(parse_unittest("Ran 2 tests in 0.0s\n\nOK\n", 1), ("fail", 2, 2))

    def test_no_summary(self):
        self.assertEqual(parse_unittest("SyntaxError: invalid syntax", 1), ("error", 0, 0))


class TasksTest(unittest.TestCase):
    def test_all_tasks_are_statically_valid(self):
        tasks = load_tasks(ROOT / "tasks")
        self.assertGreater(len(tasks), 0)
        ids = [t.id for t in tasks]
        self.assertEqual(len(ids), len(set(ids)), "duplicate task ids")
        for t in tasks:
            with self.subTest(task=t.id):
                self.assertEqual(validate_task(t), [])


class ReportTest(unittest.TestCase):
    def test_build_site_with_one_run(self):
        tasks = load_tasks(ROOT / "tasks")
        with tempfile.TemporaryDirectory() as tmp:
            recs = [{"task_id": t.id, "category": t.category, "difficulty": t.difficulty, "status": "pass",
                     "tests_total": 3, "tests_passed": 3, "response": "<script>x</script>"} for t in tasks]
            for run_id, model, digest in [("r1", "m", taskset_digest(tasks)), ("r0", "old-model", "0000000000000000")]:
                run_dir = Path(tmp) / "results" / run_id
                run_dir.mkdir(parents=True)
                (run_dir / "meta.json").write_text(json.dumps(
                    {"run_id": run_id, "model": model, "taskset_digest": digest, "started_utc": "2026-01-01T00:00:00Z"}))
                (run_dir / "results.jsonl").write_text("\n".join(json.dumps(r) for r in recs))
            index = build_site(Path(tmp) / "results", Path(tmp) / "site", ROOT / "tasks").read_text()
            board = index.split("<h2>Task set</h2>")[0]
            self.assertIn("100.0%", board)
            self.assertIn("run-r1.html", board)
            self.assertNotIn("old-model", board)  # a run on another task set is listed, not ranked
            self.assertIn("old-model", index)
            run_page = (Path(tmp) / "site" / "run-r1.html").read_text()
            self.assertNotIn("<script>x</script>", run_page)
            self.assertIn("&lt;script&gt;", run_page)


if __name__ == "__main__":
    unittest.main()
