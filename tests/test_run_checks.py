"""``scripts/run_checks.py`` is what CI runs, so it is watched failing.

A runner that swallowed a failure, an import error or a dead worker would turn every other
test in this folder off without a word.
"""
from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from scripts import run_checks

REPO_ROOT = Path(__file__).resolve().parent.parent

GOOD = """
import unittest
class Good(unittest.TestCase):
    def test_a(self): pass
    def test_b(self): pass
class Shared(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.ready = True
    def test_c(self): self.assertTrue(self.ready)
    def test_d(self): self.assertTrue(self.ready)
"""


class RunnerTests(unittest.TestCase):
    def _run(self, name: str, source: str) -> "tuple[bool, str]":
        """Run a planted one-module suite. ``name`` is unique: modules stay imported."""
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, f"{name}.py").write_text(source, encoding="utf-8")
            with contextlib.redirect_stdout(output):
                passed = run_checks.run_tests(1, folder)
        return passed, output.getvalue()

    def test_a_clean_suite_passes_and_every_test_runs(self) -> None:
        passed, output = self._run("test_planted_good", GOOD)
        self.assertTrue(passed, output)
        self.assertIn("ran 4 of 4 tests", output)

    def test_a_failing_test_fails_the_run_by_name(self) -> None:
        passed, output = self._run(
            "test_planted_bad", GOOD + "    def test_e(self): self.assertEqual(1, 2)\n")
        self.assertFalse(passed)
        self.assertIn("test_planted_bad.Shared", output)
        self.assertIn("1 != 2", output)

    def test_a_failing_subtest_fails_the_run(self) -> None:
        passed, _output = self._run("test_planted_sub", GOOD + (
            "    def test_e(self):\n"
            "        with self.subTest(n=1): self.fail('planted')\n"))
        self.assertFalse(passed)

    def test_a_module_that_does_not_import_fails_the_run(self) -> None:
        passed, output = self._run("test_planted_import", "import no_such_module_anywhere\n")
        self.assertFalse(passed)
        self.assertIn("does not import", output)

    def test_a_worker_that_dies_fails_the_run(self) -> None:
        passed, _output = self._run(
            "test_planted_death", GOOD + "    def test_e(self): __import__('os')._exit(0)\n")
        self.assertFalse(passed)

    def test_an_empty_suite_fails_the_run(self) -> None:
        self.assertFalse(self._run("test_planted_empty", "")[0])

    def test_a_failing_gate_fails_the_run(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(run_checks.run_gates(1, ("-c pass",)))
            self.assertFalse(run_checks.run_gates(2, ("-c pass", "-c raise(SystemExit(1))")))

    def test_every_gate_names_a_script_that_exists(self) -> None:
        for gate in run_checks.GATES:
            with self.subTest(gate=gate):
                self.assertTrue((REPO_ROOT / gate.split()[0]).is_file())


if __name__ == "__main__":
    unittest.main()
