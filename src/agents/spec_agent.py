"""Spec Agent: turns a plain request into requirements, edge cases and test cases."""

from __future__ import annotations

from ..schemas import SpecArtifact

SYSTEM = (
    "You are a product and requirements engineer. Turn the request into a precise spec for ONE "
    "small pure-Python module named solution.py. List concrete requirements, edge cases and "
    "test cases (inputs and expected outputs), and the exact function signatures in `interfaces`. "
    "No networking, files or external packages."
)


class SpecAgent:
    def __init__(self, llm):
        self.llm = llm

    def run(self, request: str) -> SpecArtifact:
        if not request.strip():
            raise ValueError("Request is empty.")
        return self.llm(SYSTEM, f"Request:\n{request.strip()[:2000]}", SpecArtifact)
