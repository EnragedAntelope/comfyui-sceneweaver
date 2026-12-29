"""Run the repo's Python checks in parallel -- the same command CI and a maintainer use.

    python scripts/run_checks.py            # the test suite, then the gates
    python scripts/run_checks.py tests      # the test suite only
    python scripts/run_checks.py gates      # the validator, distributions and sweeps only
    python scripts/run_checks.py --jobs 2

``python -m unittest discover -s tests -t . -v`` runs the same tests in one process. This
script exists because that takes many minutes on one core and the tests share nothing: it
discovers the suite the same way, hands each test to a worker process and adds the results
up. It installs nothing and imports only the standard library, so it proves the same
"no dependencies" property.

**It must never pass by running less.** The number of tests each worker reports is compared
with the number discovered; a module that fails to import, a worker that dies or a test that
goes missing fails the run.

``GATES`` is the one list of gates. A gate is a command that can exit 1; a script that only
prints a report does not belong here.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import os
import subprocess
import sys
import time
import unittest
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent

_SWEEP = "scripts/coherence_sweep.py --gate"
GATES: "tuple[str, ...]" = (
    "tests/validate_data.py",
    # Bias has no single-scene symptom, so it is measured. Baselines: docs/architecture.md.
    *(f"scripts/sample_distribution.py --pack {pack} --seeds 1000" for pack in ("scifi", "fantasy", "horror")),
    # The user's own graph, a Scene Entity wired into the Scene Weaver.
    "scripts/concern_audit.py --seeds 600 --gate",
    # Thousands of seeds, which is what finds a rare draw the tests' few hundred miss.
    *(f"{_SWEEP} --pack {pack} --path {path}"
      for pack in ("scifi", "fantasy", "horror") for path in ("wired", "unwired")),
    # The relation and twin-act classes only exist once a second subject does.
    *(f"{_SWEEP} --pack {pack} --entities 2 --seeds 1500 --path unwired"
      for pack in ("scifi", "fantasy", "horror")),
)


def _prepare(folder: str = "") -> None:
    """Make ``tests`` importable as a package; its ``__init__`` registers the stub.

    ``folder`` is a planted suite's own folder (``tests/test_run_checks.py``).
    """
    os.chdir(_ROOT)
    for entry in (folder, str(_ROOT)):
        if entry and entry not in sys.path:
            sys.path.insert(0, entry)
    import tests  # noqa: F401


def _flatten(suite: unittest.TestSuite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _flatten(item)
        else:
            yield item


def plan(cases) -> "dict[str, int]":
    """``{name to load: tests it holds}``. A class with its own ``setUpClass`` stays whole."""
    units: "dict[str, int]" = {}
    for case in cases:
        cls = type(case)
        shared = cls.setUpClass.__func__ is not unittest.TestCase.setUpClass.__func__
        name = f"{cls.__module__}.{cls.__qualname__}" if shared else case.id()
        units[name] = units.get(name, 0) + 1
    return units


def run_unit(name: str) -> "tuple[str, int, bool, str, float]":
    """``(name, tests run, passed, output, seconds)`` for one unit, in a worker."""
    started = time.perf_counter()
    output = io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        suite = unittest.defaultTestLoader.loadTestsFromName(name)
        result = unittest.TextTestRunner(stream=output, verbosity=0).run(suite)
    return name, result.testsRun, result.wasSuccessful(), output.getvalue(), time.perf_counter() - started


def run_tests(jobs: int, folder: str = "") -> bool:
    """Run the repo's suite, or the planted one in ``folder``."""
    loader = unittest.TestLoader()
    # ``top_level_dir`` is ``-t .``: it makes ``tests`` a real package.
    units = plan(_flatten(loader.discover(folder or "tests", top_level_dir=folder or ".")))
    if loader.errors:
        print("\n".join(loader.errors))
        print("FAILED -- a test module does not import.")
        return False
    expected = sum(units.values())
    if not expected:
        print("FAILED -- no tests were discovered.")
        return False
    ran, failed, times = 0, [], []
    try:
        with ProcessPoolExecutor(jobs, initializer=_prepare, initargs=(folder,)) as pool:
            for future in as_completed([pool.submit(run_unit, name) for name in units]):
                name, count, passed, output, seconds = future.result()
                ran += count
                times.append((seconds, name))
                if not passed or count != units[name]:
                    failed.append(name)
                    print(f"\n{name}: ran {count} of {units[name]}\n{output}", flush=True)
    except BrokenProcessPool as error:
        print(f"FAILED -- a worker process died: {error}")
        return False
    print("slowest:")
    for seconds, name in sorted(times, reverse=True)[:5]:
        print(f"  {seconds:6.1f}s  {name}")
    print(f"ran {ran} of {expected} tests on {jobs} workers")
    if failed or ran != expected:
        print("FAILED -- " + (", ".join(sorted(failed)) or "some tests never ran"))
        return False
    print("OK")
    return True


def _run_gate(command: str) -> "tuple[str, int, str, float]":
    started = time.perf_counter()
    done = subprocess.run(
        [sys.executable, *command.split()], cwd=_ROOT, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    return command, done.returncode, done.stdout, time.perf_counter() - started


def run_gates(jobs: int, gates: "tuple[str, ...]" = GATES) -> bool:
    failed = []
    with ThreadPoolExecutor(jobs) as pool:
        for future in as_completed([pool.submit(_run_gate, gate) for gate in gates]):
            command, code, output, seconds = future.result()
            print(f"\n=== {command}  ({seconds:.1f}s, exit {code})\n{output}", flush=True)
            if code:
                failed.append(command)
    print("FAILED -- " + "; ".join(sorted(failed)) if failed else f"OK -- {len(gates)} gates")
    return not failed


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="?", choices=("all", "tests", "gates"), default="all")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    args = parser.parse_args(argv)
    _prepare()
    passed = True
    if args.what in ("all", "tests"):
        passed = run_tests(args.jobs)
    if args.what in ("all", "gates"):
        passed = run_gates(args.jobs) and passed
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
