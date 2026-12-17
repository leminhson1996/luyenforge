"""Runs a learner's code against an exercise's tests.

Two modes, chosen by FORGE_RUNNER (auto | docker | local, default auto):

docker  A throwaway container from the forge-runner image: no network, read-only
        root filesystem, non-root user, all capabilities dropped, no privilege
        escalation, and CPU / memory / process limits. The code is mounted
        read-only; the only writable places are a small /tmp and the report dir.
local   A subprocess with a timeout and a minimal environment. Not a sandbox:
        only acceptable for your own code. Used when Docker is unavailable.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .content import Exercise

MAX_OUTPUT = 6000
MAX_CODE_BYTES = 200_000
RUNNER_IMAGE = os.environ.get("FORGE_RUNNER_IMAGE", "forge-runner:1")

_docker_check: tuple[float, bool] = (0.0, False)


def docker_ready() -> bool:
    """True if the Docker daemon answers and the runner image exists (cached for 30s)."""
    global _docker_check
    checked_at, ok = _docker_check
    if time.monotonic() - checked_at < 30 and checked_at:
        return ok
    try:
        ok = subprocess.run(
            ["docker", "image", "inspect", RUNNER_IMAGE],
            capture_output=True, timeout=8,
        ).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    _docker_check = (time.monotonic(), ok)
    return ok


def runner_mode() -> str:
    """The mode the next run will use: "docker" or "local"."""
    wanted = os.environ.get("FORGE_RUNNER", "auto").lower()
    if wanted == "local":
        return "local"
    if wanted == "docker":
        return "docker"
    return "docker" if docker_ready() else "local"


def _runs_dir() -> Path:
    # under the repo (inside /Users), which Docker Desktop shares with its VM by default
    d = Path(os.environ.get("FORGE_RUNS_DIR", Path(__file__).resolve().parents[1] / "data" / "runs"))
    d.mkdir(parents=True, exist_ok=True)
    return d


@dataclass
class TestResult:
    name: str
    status: str  # passed | failed | error | skipped
    message: str = ""


@dataclass
class RunResult:
    passed: bool
    tests_passed: int
    tests_total: int
    timed_out: bool
    output: str
    tests: list[TestResult] = field(default_factory=list)
    sandbox: str = "local"

    def to_dict(self) -> dict:
        return asdict(self)


def _tail(text: str) -> str:
    return text if len(text) <= MAX_OUTPUT else "… (truncated)\n" + text[-MAX_OUTPUT:]


def _parse_junit(path: Path) -> list[TestResult]:
    if not path.exists():
        return []
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        return []
    results = []
    for case in root.iter("testcase"):
        name = case.get("name", "?")
        status, message = "passed", ""
        for kind in ("failure", "error", "skipped"):
            node = case.find(kind)
            if node is not None:
                status = "failed" if kind == "failure" else kind
                message = (node.get("message") or "").strip() or (node.text or "").strip()
                break
        results.append(TestResult(name=name, status=status, message=message[:1500]))
    return results


PYTEST_ARGS = ["-m", "pytest", "tests", "-q", "--tb=short", "--no-header", "-p", "no:cacheprovider"]


def _local_command(work: Path, out: Path) -> tuple[list[str], dict, str | None]:
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(work),
        "PYTHONPATH": str(work),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    return [sys.executable, *PYTEST_ARGS, f"--junitxml={out / 'report.xml'}"], env, None


def _docker_command(work: Path, out: Path) -> tuple[list[str], dict, str | None]:
    name = f"forge-run-{uuid.uuid4().hex[:12]}"
    cmd = [
        "docker", "run", "--rm", "--name", name,
        "--network", "none",
        "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--user", "10001:10001",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--memory", "512m", "--memory-swap", "512m", "--cpus", "1", "--pids-limit", "128",
        "-e", "PYTHONPATH=/work", "-e", "HOME=/tmp",
        "-v", f"{work}:/work:ro", "-v", f"{out}:/out:rw",
        "-w", "/work",
        RUNNER_IMAGE, "python", *PYTEST_ARGS, "--junitxml=/out/report.xml",
    ]
    return cmd, dict(os.environ), name


def run_exercise(exercise: Exercise, code: str) -> RunResult:
    mode = runner_mode()
    if len(code.encode("utf-8")) > MAX_CODE_BYTES:
        return RunResult(False, 0, 0, False, "Your code is too large to run.", sandbox=mode)
    if mode == "docker" and not docker_ready():
        return RunResult(
            False, 0, 0, False,
            "FORGE_RUNNER=docker but the sandbox image is not available. "
            "Start Docker and run docker/build.sh.", sandbox=mode,
        )

    with tempfile.TemporaryDirectory(prefix="run-", dir=_runs_dir()) as tmp:
        work, out = Path(tmp) / "work", Path(tmp) / "out"
        work.mkdir()
        out.mkdir()
        (work / exercise.entry_file).write_text(code, encoding="utf-8")
        shutil.copytree(exercise.tests_dir, work / "tests")
        if mode == "docker":
            # the container runs as an unrelated uid: let it read the code and write the report
            for path in [Path(tmp), work, *work.rglob("*")]:
                path.chmod(0o755 if path.is_dir() else 0o644)
            out.chmod(0o777)
        cmd, env, container = (_docker_command if mode == "docker" else _local_command)(work, out)
        # a container start adds a second or two on top of the test time
        timeout = exercise.timeout_seconds + (10 if mode == "docker" else 0)
        try:
            proc = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            if container:
                subprocess.run(["docker", "kill", container], capture_output=True)
            out_text = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            return RunResult(
                False, 0, 0, True,
                _tail(out_text + f"\nTimed out after {exercise.timeout_seconds}s. Is there an infinite loop?"),
                sandbox=mode,
            )

        tests = _parse_junit(out / "report.xml")
        passed_count = sum(1 for t in tests if t.status == "passed")
        total = len(tests)
        output = proc.stdout + (("\n" + proc.stderr) if proc.stderr.strip() else "")
        if mode == "docker" and proc.returncode == 137:
            output += "\nThe sandbox killed the run (memory limit is 512 MB)."
        return RunResult(
            passed=proc.returncode == 0 and total > 0 and passed_count == total,
            tests_passed=passed_count,
            tests_total=total,
            timed_out=False,
            output=_tail(output.strip()),
            tests=tests,
            sandbox=mode,
        )
