"""Worker copies of the library and a small parallel job runner.

Each worker owns one private copy of target/validators (src, tests and the
upstream pytest configuration). A job writes a mutant into that copy, runs
pytest there and puts the original file back. Because upstream's own
configuration sets `pythonpath = ["src"]`, a run inside a copy always imports
the copy's source; `Pool.selfcheck()` proves this before any measurement.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import time
from typing import Callable, Sequence, TypeVar
import xml.etree.ElementTree as ET

from .config import OUR_TESTS, PYTHON, TARGET, TIMEOUT_S, WORK, module_file
from .mutants import Mutant, original_source

T = TypeVar("T")
R = TypeVar("R")

IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache", ".hypothesis")


@dataclass
class Run:
    status: str  # "pass" | "fail" | "timeout" | "error"
    exit_code: int | None
    seconds: float
    failed: list[str] = field(default_factory=list)  # test ids, only with junit=True
    passed: list[str] = field(default_factory=list)
    messages: dict[str, str] = field(default_factory=dict)  # failure text per failed test
    tail: str = ""


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", PYTHONHASHSEED="0")
    return env


def _kill_tree(proc: subprocess.Popen) -> None:
    """Kill a process and its children (a venv python.exe on Windows is only a launcher)."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        import signal

        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def run_pytest(
    copy: Path, args: Sequence[str], *, junit: bool = False, timeout: int = TIMEOUT_S
) -> Run:
    """Run pytest inside a worker copy and classify the outcome."""
    cmd = [PYTHON, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args]
    xml = copy / "junit.xml"
    if junit:
        xml.unlink(missing_ok=True)
        cmd += [f"--junitxml={xml}", "-o", "junit_family=xunit1"]
    kwargs = {"start_new_session": True} if sys.platform != "win32" else {}
    t0 = time.time()
    proc = subprocess.Popen(
        cmd,
        cwd=copy,
        env=_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        **kwargs,
    )
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        proc.communicate()
        return Run("timeout", None, time.time() - t0)
    secs = time.time() - t0
    code = proc.returncode
    # pytest: 0 all passed, 1 some failed, 2 interrupted, others = misuse. A mutant that
    # breaks an import interrupts the session during collection, which counts as a kill;
    # any other interruption (e.g. a KeyboardInterrupt) says nothing about the mutant.
    if code == 2:
        status = "fail" if " during collection" in out else "error"
    else:
        status = {0: "pass", 1: "fail"}.get(code, "error")
    run = Run(status, code, secs, tail=out[-1500:])
    if junit and xml.exists():
        for case in ET.parse(xml).getroot().iter("testcase"):
            test_id = f"{case.get('file') or case.get('classname')}::{case.get('name')}"
            problem = case.find("failure")
            if problem is None:
                problem = case.find("error")
            skipped = case.find("skipped") is not None
            if problem is not None:
                run.failed.append(test_id)
                run.messages[test_id] = (problem.text or problem.get("message") or "")[-1200:]
            elif not skipped:
                run.passed.append(test_id)
    return run


def apply_mutant(copy: Path, mutant: Mutant) -> None:
    (copy / module_file(mutant.module)).write_text(mutant.source, encoding="utf-8", newline="\n")


def restore(copy: Path, module: str) -> None:
    (copy / module_file(module)).write_text(original_source(module), encoding="utf-8", newline="\n")


class Pool:
    """N private copies of the target; jobs run in threads, one copy per thread."""

    def __init__(
        self,
        name: str,
        workers: int,
        *,
        with_our_tests: bool = False,
        extra_dirs: dict[str, Path] | None = None,
    ):
        self.root = WORK / name
        if self.root.exists():
            shutil.rmtree(self.root, ignore_errors=True)
        self.copies = []
        for i in range(workers):
            dest = self.root / str(i)
            dest.mkdir(parents=True)
            for part in ("src", "tests"):
                shutil.copytree(TARGET / part, dest / part, ignore=IGNORE)
            shutil.copy2(TARGET / "pyproject.toml", dest / "pyproject.toml")
            if with_our_tests:
                shutil.copytree(OUR_TESTS, dest / "g33tests", ignore=IGNORE)
            for name_in_copy, source in (extra_dirs or {}).items():
                shutil.copytree(source, dest / name_in_copy, ignore=IGNORE)
            self.copies.append(dest)
        self.selfcheck()

    def selfcheck(self) -> None:
        """The clean copy must pass; a copy with a broken module must fail."""
        copy = self.copies[0]
        probe = ["tests/test_slug.py"]
        clean = run_pytest(copy, probe)
        broken_src = original_source("slug") + "\nraise RuntimeError('g33 canary')\n"
        (copy / module_file("slug")).write_text(broken_src, encoding="utf-8", newline="\n")
        try:
            broken = run_pytest(copy, probe)
        finally:
            restore(copy, "slug")
        if clean.status != "pass" or broken.status != "fail":
            raise RuntimeError(
                f"pool self-check failed: clean={clean.status} "
                f"broken={broken.status}\n{clean.tail}\n{broken.tail}"
            )

    def map(
        self,
        jobs: Sequence[T],
        fn: Callable[[Path, T], R],
        progress: Callable[[int, int], None] | None = None,
    ) -> list[R]:
        """Run fn(copy, job) for every job; results come back in job order."""
        todo: queue.Queue[tuple[int, T]] = queue.Queue()
        for item in enumerate(jobs):
            todo.put(item)
        results: list[R | None] = [None] * len(jobs)
        errors: list[BaseException] = []
        done = 0
        lock = threading.Lock()

        def worker(copy: Path) -> None:
            nonlocal done
            while not errors:
                try:
                    i, job = todo.get_nowait()
                except queue.Empty:
                    return
                try:
                    results[i] = fn(copy, job)
                except BaseException as exc:  # noqa: BLE001 - reported to the caller below
                    errors.append(exc)
                    return
                with lock:
                    done += 1
                    if progress:
                        progress(done, len(jobs))

        threads = [threading.Thread(target=worker, args=(c,), daemon=True) for c in self.copies]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        if errors:
            raise errors[0]
        return results  # type: ignore[return-value]

    def close(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)
