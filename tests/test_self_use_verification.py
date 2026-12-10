from pathlib import Path

import scripts.self_use_verification as sv


def test_build_verification_steps_default():
    report = Path(".tmp/self_use_readiness_report.json")
    steps = sv.build_verification_steps(report)
    names = [step.name for step in steps]
    assert names == [
        "self_use_readiness_check",
        "self_use_readiness_replay",
        "self_use_audit",
        "self_use_readiness_check_strict",
        "self_use_readiness_replay_strict",
        "self_use_audit_strict",
        "self_use_trial_report_check",
    ]


def test_build_verification_steps_minimal():
    steps = sv.build_verification_steps(
        Path(".tmp/self_use_readiness_report.json"),
        include_strict=False,
        include_trial_report_check=False,
        include_audit_strict=False,
    )
    assert [step.name for step in steps] == [
        "self_use_readiness_check",
        "self_use_readiness_replay",
        "self_use_audit",
    ]


def test_build_verification_steps_include_help():
    steps = sv.build_verification_steps(
        Path(".tmp/self_use_readiness_report.json"),
        include_strict=False,
        include_trial_report_check=False,
        include_audit_strict=False,
        include_help=True,
    )
    assert steps[-1].name == "production_preflight_help"
    assert "--help" in steps[-1].command
    assert "--forwarded-allow-ips=*" in steps[-1].command


def test_build_verification_steps_include_entry_matrix_check():
    steps = sv.build_verification_steps(
        Path(".tmp/self_use_readiness_report.json"),
        include_strict=False,
        include_trial_report_check=False,
        include_audit_strict=False,
        include_entry_matrix_check=True,
    )
    assert [step.name for step in steps] == [
        "self_use_readiness_check",
        "self_use_readiness_replay",
        "self_use_audit",
        "entry_matrix_check",
    ]


def test_run_all_continues_on_failure(monkeypatch):
    calls: list[str] = []

    class DummyResult:
        def __init__(self, code: int):
            self.returncode = code

    def fake_run(command, cwd=None, check=False):
        calls.append(command[1])
        if command[1].endswith("self_use_readiness_check.py") or command[1].endswith("self_use_audit.py"):
            return DummyResult(1)
        return DummyResult(0)

    monkeypatch.setattr(sv.subprocess, "run", fake_run)

    ok, failed = sv.run_all(
        [
            sv.VerificationStep("first", ["py", "scripts/self_use_readiness_check.py"]),
            sv.VerificationStep("second", ["py", "scripts/self_use_readiness_replay_check.py"]),
            sv.VerificationStep("third", ["py", "scripts/self_use_audit.py"]),
        ],
        stop_on_failure=False,
    )

    assert ok is False
    assert failed == "first"
    assert calls == [
        "scripts/self_use_readiness_check.py",
        "scripts/self_use_readiness_replay_check.py",
        "scripts/self_use_audit.py",
    ]


def test_run_all_stops_on_first_failure(monkeypatch):
    calls: list[str] = []

    class DummyResult:
        def __init__(self, code: int):
            self.returncode = code

    def fake_run(command, cwd=None, check=False):
        calls.append(command[1])
        if command[1].endswith("self_use_readiness_replay_check.py"):
            return DummyResult(1)
        return DummyResult(0)

    monkeypatch.setattr(sv.subprocess, "run", fake_run)

    ok, failed = sv.run_all(
        [
            sv.VerificationStep("first", ["py", "scripts/self_use_readiness_check.py"]),
            sv.VerificationStep("second", ["py", "scripts/self_use_readiness_replay_check.py"]),
            sv.VerificationStep("third", ["py", "scripts/self_use_trial_report_check.py"]),
        ],
        stop_on_failure=True,
    )

    assert ok is False
    assert failed == "second"
    assert calls == [
        "scripts/self_use_readiness_check.py",
        "scripts/self_use_readiness_replay_check.py",
    ]
