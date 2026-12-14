"""Typed artifacts the agents pass to each other (instead of raw chat history)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class SpecArtifact(BaseModel):
    feature_name: str = Field(min_length=1, max_length=100)
    requirements: list[str] = Field(min_length=1)
    test_cases: list[str] = Field(min_length=1)
    interfaces: str = Field(min_length=1, description="Function signatures the code must expose")

    @field_validator("feature_name")
    @classmethod
    def no_path_chars(cls, v: str) -> str:
        if any(c in v for c in ("/", "\\", ";", "`", "$")):
            raise ValueError("feature_name must be a plain name")
        return v.strip()


class CodeArtifact(BaseModel):
    implementation_code: str = Field(min_length=1)
    test_code: str = Field(min_length=1)
    iteration: int = Field(ge=1)


class QAReport(BaseModel):
    tests_passed: bool
    total_tests: int = Field(ge=0)
    failed_tests: int = Field(ge=0)
    execution_output: str = Field(max_length=4000)
    review_feedback: list[str] = Field(default_factory=list)
    status: Literal["PASSED", "NEEDS_REVISION", "MAX_CYCLES_EXCEEDED"]
