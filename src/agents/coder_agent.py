"""Coder Agent: writes solution.py and test_solution.py from the spec.

On a retry it sees ONLY the spec, its own latest code and the latest QA report, never the full
history of earlier attempts (keeps the prompt small and focused).
"""

from __future__ import annotations

from typing import Optional

from ..schemas import CodeArtifact, QAReport, SpecArtifact

SYSTEM = (
    "You are a senior Python engineer. Write `implementation_code` for solution.py and "
    "`test_code` for test_solution.py (pytest, `from solution import ...`). Cover every test case "
    "in the spec. Standard library only. If a QA report is given, fix exactly what failed and keep "
    "what passed."
)


def build_prompt(spec: SpecArtifact, previous: Optional[CodeArtifact], report: Optional[QAReport]) -> str:
    parts = [f"SPEC:\n{spec.model_dump_json(indent=2)}"]
    if previous is not None and report is not None:
        parts.append(f"YOUR LATEST CODE (attempt {previous.iteration}):\n--- solution.py ---\n{previous.implementation_code}"
                     f"\n--- test_solution.py ---\n{previous.test_code}")
        parts.append(f"LATEST QA REPORT:\nstatus={report.status} failed={report.failed_tests}/{report.total_tests}\n"
                     f"feedback={report.review_feedback}\noutput:\n{report.execution_output[-2000:]}")
    return "\n\n".join(parts)


class CoderAgent:
    def __init__(self, llm):
        self.llm = llm

    def run(self, spec: SpecArtifact, iteration: int, previous: Optional[CodeArtifact] = None,
            report: Optional[QAReport] = None) -> CodeArtifact:
        art = self.llm(SYSTEM, build_prompt(spec, previous, report), CodeArtifact)
        return art.model_copy(update={"iteration": iteration})
