"""Reviewer/QA Agent: runs the tests in the sandbox and writes the QA report.

PASS/FAIL comes ONLY from pytest's exit code. An optional LLM may add review comments, but it
cannot change tests_passed or status, so it cannot "agree" a failing run into a pass.
"""

from __future__ import annotations

import ast
from typing import Optional

from pydantic import BaseModel

from ..sandbox import run_tests
from ..schemas import CodeArtifact, QAReport


class ReviewNotes(BaseModel):
    review_feedback: list[str]


SYSTEM = (
    "You are a strict code reviewer. Given failing pytest output and the code, list the specific "
    "changes needed, one per item. Do not say whether tests passed; that is decided elsewhere."
)


def syntax_errors(code: CodeArtifact) -> list[str]:
    problems = []
    for name, src in (("solution.py", code.implementation_code), ("test_solution.py", code.test_code)):
        try:
            ast.parse(src)
        except SyntaxError as e:
            problems.append(f"{name}: SyntaxError on line {e.lineno}: {e.msg}")
    return problems


class ReviewerAgent:
    def __init__(self, llm=None, timeout: int = 10):
        self.llm, self.timeout = llm, timeout

    def run(self, code: CodeArtifact) -> QAReport:
        feedback = syntax_errors(code)
        result = run_tests(code, timeout=self.timeout)
        passed = result.exit_code == 0 and not result.timed_out  # deterministic, from the real process
        if result.timed_out:
            feedback.append(f"Tests were killed after {self.timeout}s. Look for an infinite loop or very slow code.")
        if not passed and result.exit_code == 5:
            feedback.append("pytest collected no tests. test_solution.py must define test_* functions.")
        if not passed and self.llm is not None:
            try:
                notes: Optional[ReviewNotes] = self.llm(
                    SYSTEM, f"pytest output:\n{result.output[-2500:]}\n\nsolution.py:\n{code.implementation_code[:4000]}", ReviewNotes
                )
                feedback += notes.review_feedback[:8]
            except Exception:
                feedback.append("Reviewer LLM unavailable; use the pytest output above.")
        return QAReport(
            tests_passed=passed,
            total_tests=result.passed + result.failed,
            failed_tests=result.failed,
            execution_output=result.output,
            review_feedback=feedback,
            status="PASSED" if passed else "NEEDS_REVISION",
        )
