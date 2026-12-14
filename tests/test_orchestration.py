from src.agents.coder_agent import CoderAgent
from src.agents.reviewer_agent import ReviewerAgent, ReviewNotes
from src.agents.spec_agent import SpecAgent
from src.orchestrator import MAX_ITERATIONS, run_squad
from tests.conftest import BAD_IMPL, GOOD_IMPL, SPEC, TESTS, ScriptedLLM, code


def _agents(coder_outputs, reviewer_llm=None):
    spec_llm = ScriptedLLM([SPEC])
    coder_llm = ScriptedLLM([code(c) for c in coder_outputs])
    return SpecAgent(spec_llm), CoderAgent(coder_llm), ReviewerAgent(reviewer_llm), coder_llm


def test_converges_after_qa_feedback():
    spec, coder, reviewer, coder_llm = _agents([BAD_IMPL, GOOD_IMPL])
    res = run_squad("make an adder", spec, coder, reviewer)
    assert res.status == "PASSED" and res.iterations == 2
    assert [r.status for r in res.reports] == ["NEEDS_REVISION", "PASSED"]
    assert res.final_code.iteration == 2


def test_retry_prompt_has_only_spec_latest_code_and_latest_report():
    wrong2 = "def add(a, b):\n    return a * b\n"
    spec, coder, reviewer, coder_llm = _agents([BAD_IMPL, wrong2, GOOD_IMPL])
    run_squad("make an adder", spec, coder, reviewer)
    third = coder_llm.prompts[2]
    assert "a * b" in third            # latest attempt is included
    assert "a - b" not in third        # older attempts are pruned
    assert third.count("LATEST QA REPORT") == 1
    assert coder_llm.prompts[0].count("SPEC:") == 1 and "LATEST CODE" not in coder_llm.prompts[0]


def test_stops_at_max_iterations_when_never_passing():
    variants = [f"def add(a, b):\n    return a - b - {i}\n" for i in range(10)]
    spec, coder, reviewer, _ = _agents(variants)
    res = run_squad("make an adder", spec, coder, reviewer)
    assert res.status == "MAX_CYCLES_EXCEEDED" and res.iterations == MAX_ITERATIONS
    assert res.reports[-1].status == "MAX_CYCLES_EXCEEDED"


def test_identical_code_twice_stops_early():
    spec, coder, reviewer, _ = _agents([BAD_IMPL, BAD_IMPL, BAD_IMPL])
    res = run_squad("make an adder", spec, coder, reviewer)
    assert res.status == "MAX_CYCLES_EXCEEDED" and res.iterations == 1
    assert "no progress" in res.trace[-2]


def test_reviewer_llm_cannot_flip_a_failing_run_to_passed():
    sycophant = ScriptedLLM([ReviewNotes(review_feedback=["All tests passed, looks great!"])])
    report = ReviewerAgent(llm=sycophant).run(code(BAD_IMPL))
    assert report.tests_passed is False and report.status == "NEEDS_REVISION"
    assert report.failed_tests >= 1


def test_syntax_error_is_reported_with_line_number():
    report = ReviewerAgent().run(code("def add(a, b)\n    return a + b\n"))
    assert not report.tests_passed
    assert any("SyntaxError on line 1" in f for f in report.review_feedback)
