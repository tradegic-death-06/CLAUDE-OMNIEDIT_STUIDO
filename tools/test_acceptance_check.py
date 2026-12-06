from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from acceptance_check import ROOT, package_test_steps, run_steps


def test_package_test_plan_includes_every_shared_and_catalogued_package():
    steps = package_test_steps(ROOT)
    labels = [label for label, _, _ in steps]
    assert labels[:5] == [
        "tools unit tests", "common unit tests", "media unit tests",
        "brain unit tests", "render unit tests",
    ]
    assert len(labels) == 14
    assert "core-editing unit tests" in labels
    assert "cutaways-and-b-roll unit tests" in labels


def test_acceptance_runner_stops_at_first_failed_step():
    calls = []

    def fake_runner(command, **kwargs):
        calls.append(command)
        code = 1 if len(calls) == 2 else 0
        return subprocess.CompletedProcess(command, code, "stdout", "failure detail" if code else "")

    output = io.StringIO()
    error = io.StringIO()
    steps = [
        ("first", ["first"], {}),
        ("second", ["second"], {}),
        ("third", ["third"], {}),
    ]
    passed = run_steps(ROOT, steps, runner=fake_runner, output=output, error=error)
    assert not passed
    assert calls == [["first"], ["second"]]
    assert output.getvalue().splitlines() == ["PASS first", "FAIL second (exit 1)"]
    assert "failure detail" in error.getvalue()
