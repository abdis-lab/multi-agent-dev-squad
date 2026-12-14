import pytest
from pydantic import ValidationError

from src.schemas import CodeArtifact, QAReport, SpecArtifact
from tests.conftest import SPEC


def test_spec_round_trip_json():
    assert SpecArtifact.model_validate_json(SPEC.model_dump_json()) == SPEC


@pytest.mark.parametrize("bad", [
    {"feature_name": "", "requirements": ["x"], "test_cases": ["y"], "interfaces": "def f()"},
    {"feature_name": "ok", "requirements": [], "test_cases": ["y"], "interfaces": "def f()"},
    {"feature_name": "../etc; rm", "requirements": ["x"], "test_cases": ["y"], "interfaces": "def f()"},
])
def test_spec_rejects_bad_payloads(bad):
    with pytest.raises(ValidationError):
        SpecArtifact.model_validate(bad)


def test_qa_status_is_restricted():
    with pytest.raises(ValidationError):
        QAReport(tests_passed=True, total_tests=1, failed_tests=0, execution_output="", status="LGTM")


def test_code_iteration_must_be_positive():
    with pytest.raises(ValidationError):
        CodeArtifact(implementation_code="x = 1", test_code="def test(): pass", iteration=0)
