"""Spec -> Coder -> QA loop with a hard iteration bound.

State machine:
    SPEC -> CODE(1) -> QA -> PASSED
                       └-> NEEDS_REVISION -> CODE(n+1) -> QA ... until n == max_iterations
                                                                    -> MAX_CYCLES_EXCEEDED
A no-progress breaker also stops early if the coder returns byte-identical code twice in a row.
"""

from __future__ import annotations

import hashlib
from typing import Callable, Optional

from pydantic import BaseModel, Field

from .agents.coder_agent import CoderAgent
from .agents.reviewer_agent import ReviewerAgent
from .agents.spec_agent import SpecAgent
from .schemas import CodeArtifact, QAReport, SpecArtifact

MAX_ITERATIONS = 4


class SquadResult(BaseModel):
    status: str
    iterations: int
    spec: SpecArtifact
    final_code: Optional[CodeArtifact] = None
    reports: list[QAReport] = Field(default_factory=list)
    trace: list[str] = Field(default_factory=list)


def _digest(code: CodeArtifact) -> str:
    return hashlib.sha256((code.implementation_code + "\0" + code.test_code).encode()).hexdigest()


def run_squad(
    request: str,
    spec_agent: SpecAgent,
    coder: CoderAgent,
    reviewer: ReviewerAgent,
    max_iterations: int = MAX_ITERATIONS,
    on_event: Callable[[str, object], None] = lambda kind, payload: None,
) -> SquadResult:
    spec = spec_agent.run(request)
    on_event("spec", spec)
    trace = [f"spec: {spec.feature_name} ({len(spec.requirements)} requirements, {len(spec.test_cases)} test cases)"]
    code: Optional[CodeArtifact] = None
    report: Optional[QAReport] = None
    reports: list[QAReport] = []
    last_digest = None

    for iteration in range(1, max_iterations + 1):
        # Context pruning: only spec + latest code + latest report go to the coder.
        code = coder.run(spec, iteration, previous=code, report=report)
        on_event("code", code)
        digest = _digest(code)
        if digest == last_digest:
            trace.append(f"iteration {iteration}: coder returned identical code; stopping (no progress)")
            break
        last_digest = digest
        report = reviewer.run(code)
        reports.append(report)
        on_event("qa", report)
        trace.append(f"iteration {iteration}: {report.status} ({report.failed_tests} failed of {report.total_tests})")
        if report.tests_passed:
            return SquadResult(status="PASSED", iterations=iteration, spec=spec, final_code=code, reports=reports, trace=trace)

    final = reports[-1].model_copy(update={"status": "MAX_CYCLES_EXCEEDED"}) if reports else None
    if final is not None:
        reports[-1] = final
    trace.append(f"stopped: tests still failing after {len(reports)} QA run(s)")
    return SquadResult(status="MAX_CYCLES_EXCEEDED", iterations=len(reports), spec=spec, final_code=code, reports=reports, trace=trace)
