"""Run generated code and its pytest suite in a separate process.

- shell=False and an argument list, so nothing in the code or file names reaches a shell
- a fresh TemporaryDirectory as the working directory, deleted afterwards
- a hard timeout (10 s by default); the process is killed when it runs over
- a minimal environment: API keys and other secrets from the parent are NOT passed in
- output is truncated so a huge traceback cannot flood the agents' context

This is process isolation, not a full security boundary: the child can still read files the
user can read and open network connections. For untrusted code in production, run the same
command in a container with no network (e.g. `docker run --network none --read-only ...`).
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from pydantic import BaseModel

from .schemas import CodeArtifact

DEFAULT_TIMEOUT = 10
MAX_OUTPUT = 3500


class SandboxResult(BaseModel):
    exit_code: int
    timed_out: bool
    passed: int
    failed: int
    duration_s: float
    output: str


def _summary_counts(text: str) -> tuple[int, int]:
    passed = sum(int(n) for n in re.findall(r"(\d+) passed", text))
    failed = sum(int(n) for n in re.findall(r"(\d+) (?:failed|error)", text))
    return passed, failed


def _truncate(text: str) -> str:
    if len(text) <= MAX_OUTPUT:
        return text
    half = MAX_OUTPUT // 2
    return text[:half] + "\n...[output truncated]...\n" + text[-half:]


def run_tests(code: CodeArtifact, timeout: int = DEFAULT_TIMEOUT) -> SandboxResult:
    with tempfile.TemporaryDirectory(prefix="squad-") as tmp:
        work = Path(tmp)
        (work / "solution.py").write_text(code.implementation_code, encoding="utf-8")
        (work / "test_solution.py").write_text(code.test_code, encoding="utf-8")
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "PYTHONPATH": str(work),
            "PYTHONDONTWRITEBYTECODE": "1",
            "HOME": str(work),
        }
        cmd = [sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", "test_solution.py"]
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd, cwd=work, env=env, shell=False, capture_output=True, text=True, timeout=timeout
            )
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
            return SandboxResult(
                exit_code=-9,
                timed_out=True,
                passed=0,
                failed=0,
                duration_s=round(time.perf_counter() - start, 2),
                output=_truncate(out + f"\nTIMEOUT: killed after {timeout}s"),
            )
        text = (proc.stdout or "") + (proc.stderr or "")
        passed, failed = _summary_counts(text)
        return SandboxResult(
            exit_code=proc.returncode,
            timed_out=False,
            passed=passed,
            failed=failed,
            duration_s=round(time.perf_counter() - start, 2),
            output=_truncate(text),
        )
