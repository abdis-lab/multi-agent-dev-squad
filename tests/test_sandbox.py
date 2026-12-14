import subprocess

from src import sandbox
from src.sandbox import run_tests
from tests.conftest import BAD_IMPL, GOOD_IMPL, code


def test_passing_suite_exits_zero():
    r = run_tests(code(GOOD_IMPL))
    assert r.exit_code == 0 and r.passed == 2 and r.failed == 0 and not r.timed_out


def test_failing_suite_reports_failures():
    r = run_tests(code(BAD_IMPL))
    assert r.exit_code != 0 and r.failed >= 1 and "assert" in r.output


def test_infinite_loop_is_killed_by_timeout():
    hang = "def add(a, b):\n    while True:\n        pass\n"
    r = run_tests(code(hang), timeout=3)
    assert r.timed_out and r.exit_code == -9 and r.duration_s < 10


def test_runs_in_a_temp_dir_that_is_deleted(tmp_path):
    marker = tmp_path / "where.txt"
    impl = f"import os\nopen({str(marker)!r}, 'w').write(os.getcwd())\ndef add(a, b):\n    return a + b\n"
    run_tests(code(impl))
    workdir = marker.read_text()
    assert "squad-" in workdir
    import os
    assert not os.path.exists(workdir)  # cleaned up after the run


def test_secrets_are_not_passed_to_generated_code(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-SHOULD-NOT-LEAK-123456")
    impl = "import os\ndef add(a, b):\n    return a + b\nLEAK = os.environ.get('OPENAI_API_KEY')\n"
    tests = "from solution import add, LEAK\n\ndef test_no_key():\n    assert LEAK is None\n"
    assert run_tests(code(impl, tests)).exit_code == 0


def test_never_uses_a_shell(monkeypatch):
    seen = {}
    real = subprocess.run

    def spy(cmd, **kw):
        seen.update(kw, cmd=cmd)
        return real(cmd, **kw)

    monkeypatch.setattr(sandbox.subprocess, "run", spy)
    run_tests(code(GOOD_IMPL + "\n# ; rm -rf / `whoami` $(id)\n"))
    assert seen["shell"] is False and isinstance(seen["cmd"], list) and seen["timeout"] == 10
