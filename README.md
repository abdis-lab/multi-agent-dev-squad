# Multi-Agent Dev Squad

[![tests](https://github.com/abdis-lab/multi-agent-dev-squad/actions/workflows/tests.yml/badge.svg)](https://github.com/abdis-lab/multi-agent-dev-squad/actions/workflows/tests.yml)

AD331 Week 7 hands-on assignment. Three agents build a small Python module together:
the **Spec Agent** writes requirements and test cases, the **Coder Agent** writes
`solution.py` and `test_solution.py`, and the **QA Agent** runs pytest in a sandboxed
subprocess. Failures go back to the coder, up to **4 iterations**.

```mermaid
flowchart LR
    U[Request] --> S[Spec Agent<br/>SpecArtifact]
    S --> C[Coder Agent<br/>CodeArtifact]
    C --> Q[QA Agent<br/>sandboxed pytest]
    Q -- exit code 0 --> P[PASSED]
    Q -- exit code != 0 --> F{iteration < 4<br/>and code changed?}
    F -- yes: spec + latest code + latest QAReport --> C
    F -- no --> X[MAX_CYCLES_EXCEEDED]
```

## Key design points

- **Typed hand-offs, no chat history:** agents exchange `SpecArtifact`, `CodeArtifact` and
  `QAReport` (Pydantic). On a retry the coder gets only the spec, its latest code and the latest
  report, so the prompt does not grow with each attempt.
- **Pass/fail from the exit code:** `tests_passed` is `exit_code == 0` from the real pytest
  process. The reviewer LLM can add comments but cannot change the result.
- **Sandbox (`src/sandbox.py`):** `subprocess.run([...], shell=False, timeout=10)` in a fresh
  `TemporaryDirectory`, with a minimal environment (no API keys passed through) and truncated
  output. This is process isolation, not a container; for untrusted code in production, run the
  same command with `docker run --network none --read-only`.
- **Termination:** hard cap of 4 iterations, plus an early stop if the coder returns the
  exact same code twice in a row.

## Setup and run

```bash
uv sync                    # or: pip install -r requirements.txt
cp .env.example .env       # add OPENAI_API_KEY
streamlit run src/app.py   # agent status board, code viewers, test console
pytest -v                  # 18 tests; agents are scripted, the sandbox runs real pytest
```

## AI use and audit

The code was written with Claude (AI). See [`ai_prompt_log.md`](ai_prompt_log.md).

## Status

- 18 tests pass, including real sandboxed pytest runs, the timeout kill and secret scrubbing.
- The squad has not been run end to end with the live OpenAI API yet, and no video walkthrough is included.
