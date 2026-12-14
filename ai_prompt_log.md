# AI Prompt and Audit Log

- **Assistant used:** Claude (Anthropic), in an agentic coding session
- **What it wrote:** all of `src/` and `tests/`, and the README
- **Honest note:** the code was generated in one session and checked against the brief's audit
  list while it was written. No separate first draft was saved, so there is no before-and-after
  diff of an earlier AI draft in this log.

## 1. Prompt

The assignment's sample prompt, used as given: `SpecArtifact`, `CodeArtifact` and `QAReport`
schemas; Spec, Coder and Reviewer/QA agents; a sandbox using `subprocess.run()` with a 10-second
timeout, a temporary directory and captured output; and an orchestrator with `max_iterations = 4`
that passes structured summaries instead of raw history.

## 2. Check against the brief's audit points

| Audit point | What the code does | Test |
|---|---|---|
| `shell=True` / command injection | `shell=False`, argument list, fixed file names, 10 s timeout, temp dir | `test_never_uses_a_shell`, `test_infinite_loop_is_killed_by_timeout`, `test_runs_in_a_temp_dir_that_is_deleted` |
| Context bloat | Retry prompt = spec + latest code + latest QA report only; output truncated to 3,500 chars | `test_retry_prompt_has_only_spec_latest_code_and_latest_report` |
| Sycophancy (LLM says tests passed) | `tests_passed` comes only from pytest's exit code; LLM notes are just comments | `test_reviewer_llm_cannot_flip_a_failing_run_to_passed` |
| Infinite refinement loops | Hard cap of 4 iterations, plus an early stop on identical code | `test_stops_at_max_iterations_when_never_passing`, `test_identical_code_twice_stops_early` |

## 3. Extra hardening beyond the brief

- The sandbox passes only `PATH`, `PYTHONPATH`, `HOME` and `PYTHONDONTWRITEBYTECODE` to the
  generated code, so it cannot read the parent's `OPENAI_API_KEY`
  (`test_secrets_are_not_passed_to_generated_code`).
- pytest exit code 5 (no tests collected) is a failure with a clear message, not a silent pass.
- A `SyntaxWarning` from an escaped character in a validator was found when the tests first ran
  and was fixed.

## 4. What was not verified

- No end-to-end run with the live OpenAI API yet. The agents are tested with scripted outputs.
  The sandbox and pytest runs are real.
