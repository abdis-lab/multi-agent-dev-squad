"""Streamlit UI: agent status board, code viewers and the test console for each iteration.

Run:  streamlit run src/app.py   (needs OPENAI_API_KEY in .env)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from src.agents.coder_agent import CoderAgent  # noqa: E402
from src.agents.llm import OpenAIStructuredLLM  # noqa: E402
from src.agents.reviewer_agent import ReviewerAgent  # noqa: E402
from src.agents.spec_agent import SpecAgent  # noqa: E402
from src.orchestrator import MAX_ITERATIONS, run_squad  # noqa: E402

st.set_page_config(page_title="3-Agent Dev Squad", page_icon="🤖", layout="wide")
st.title("🤖 3-Agent Dev Squad")
st.caption("Spec Agent → Coder Agent → QA Agent (real pytest in a sandbox) → fix → repeat, at most 4 times.")

if not os.environ.get("OPENAI_API_KEY"):
    st.error("OPENAI_API_KEY is not set. Copy .env.example to .env and add your key.")
    st.stop()

model = st.sidebar.selectbox("Model", ["gpt-4o-mini", "gpt-4o"])
max_iter = st.sidebar.slider("Max iterations", 1, MAX_ITERATIONS, MAX_ITERATIONS)
request = st.text_area(
    "What should the squad build?",
    "A function parse_duration(text) that turns strings like '1h30m', '45s' or '2h' into total seconds, "
    "and raises ValueError for empty or malformed input.",
)

if st.button("Run squad", type="primary"):
    llm = OpenAIStructuredLLM(model)
    board = st.container()

    def on_event(kind, payload):
        with board:
            if kind == "spec":
                with st.expander("📋 Spec Agent: spec ready", expanded=False):
                    st.json(payload.model_dump())
            elif kind == "code":
                with st.expander(f"💻 Coder Agent: attempt {payload.iteration}"):
                    st.code(payload.implementation_code, language="python")
                    st.code(payload.test_code, language="python")
            elif kind == "qa":
                icon = "✅" if payload.tests_passed else "❌"
                st.write(f"{icon} QA Agent: {payload.status} · {payload.failed_tests} failed of {payload.total_tests}")
                st.code(payload.execution_output[-1500:], language="text")
                for f in payload.review_feedback:
                    st.caption(f"• {f}")

    with st.spinner("Agents working..."):
        result = run_squad(request, SpecAgent(llm), CoderAgent(llm), ReviewerAgent(llm), max_iterations=max_iter, on_event=on_event)
    (st.success if result.status == "PASSED" else st.error)(f"{result.status} after {result.iterations} iteration(s)")
    st.write("\n".join(f"- {t}" for t in result.trace))
