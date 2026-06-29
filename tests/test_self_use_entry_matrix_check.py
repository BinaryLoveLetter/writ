import copy
import json

from pathlib import Path

from scripts import self_use_entry_matrix_check as matrix


def _scenario_by_name(name: str):
    return copy.deepcopy(next(req for req in matrix.DOC_VERIFICATION_BLOCK_REQUIREMENTS if req["name"] == name))


def _scenario_for(path: Path):
    req = copy.deepcopy(matrix.DOC_VERIFICATION_BLOCK_REQUIREMENTS[0])
    req["path"] = path
    return [req]


def _sample_doc(content: str, tmp_path: Path, name: str = "SELF_USE_ACCEPTANCE.md") -> Path:
    doc = tmp_path / name
    doc.write_text(content, encoding="utf-8")
    return doc


def test_verification_block_check_detects_balanced_fenced_commands(tmp_path: Path):
    doc = _sample_doc(
        """
```powershell
python scripts/self_use_verification.py
scripts/self_use_verification.bat
```

```bash
./scripts/self_use_verification.sh
```

```powershell
python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
scripts/self_use_verification.bat --skip-strict --skip-audit-strict --skip-trial-report-check
```

```bash
./scripts/self_use_verification.sh --skip-strict --skip-audit-strict --skip-trial-report-check
```

```powershell
python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
scripts/self_use_verification.bat --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```

```bash
./scripts/self_use_verification.sh --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```
""",
        tmp_path,
    )
    checks = matrix._check_verification_blocks(_scenario_for(doc))

    assert all(item.passed for item in checks), [item.message for item in checks]
    assert len(checks) == 3


def test_check_entry_can_display_external_path(tmp_path: Path):
    external = tmp_path / "external_script.py"
    external.write_text("import argparse\nparser = argparse.ArgumentParser()\n")
    entry = {
        "name": "external-script",
        "path": external,
        "kind": "python",
    }

    checks = matrix._check_entry(entry)
    assert len(checks) == 1
    assert checks[0].path == str(external)


def test_verification_block_check_accepts_windows_backslash_and_no_dot_shell_prefix(tmp_path: Path):
    req = _scenario_by_name("manual_actions_verification_blocks")
    req["path"] = _sample_doc(
        """
```powershell
python scripts/self_use_verification.py
scripts\\self_use_verification.bat
```

```bash
scripts/self_use_verification.sh
```

```powershell
python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
scripts\\self_use_verification.bat --skip-strict --skip-audit-strict --skip-trial-report-check
```

```bash
scripts/self_use_verification.sh --skip-strict --skip-audit-strict --skip-trial-report-check
```

```powershell
python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
scripts\\self_use_verification.bat --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```

```bash
scripts/self_use_verification.sh --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```
""",
        tmp_path,
    )
    checks = matrix._check_verification_blocks([req])

    assert all(item.passed for item in checks)


def test_verification_block_check_accepts_readme_python_only_blocks(tmp_path: Path):
    req = _scenario_by_name("readme_verification_blocks")
    req["path"] = _sample_doc(
        """
```powershell
python scripts/self_use_verification.py
```

```powershell
python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
```

```powershell
python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
```
""",
        tmp_path,
        "README.md",
    )
    checks = matrix._check_verification_blocks([req])

    assert checks[0].name == "readme_verification_blocks-default"
    assert checks[0].passed is True
    assert checks[1].name == "readme_verification_blocks-quick"
    assert checks[1].passed is True
    assert checks[2].name == "readme_verification_blocks-review"
    assert checks[2].passed is False


def test_verification_block_check_rejects_shared_block_for_multiple_scenarios(tmp_path: Path):
    req = _scenario_by_name("self_use_acceptance_verification_blocks")
    req["path"] = _sample_doc(
        """
```powershell
python scripts/self_use_verification.py
scripts/self_use_verification.bat
scripts/self_use_verification.sh
python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
scripts/self_use_verification.bat --skip-strict --skip-audit-strict --skip-trial-report-check
scripts/self_use_verification.sh --skip-strict --skip-audit-strict --skip-trial-report-check
python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
scripts/self_use_verification.bat --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
scripts/self_use_verification.sh --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```
""",
        tmp_path,
    )
    checks = matrix._check_verification_blocks([req])

    assert checks[0].name == "self_use_acceptance_verification_blocks-default"
    assert checks[0].passed is False
    assert "isolated" in checks[0].message
    assert checks[1].name == "self_use_acceptance_verification_blocks-quick"
    assert checks[1].passed is False
    assert checks[2].name == "self_use_acceptance_verification_blocks-review"
    assert checks[2].passed is False
    assert checks[3].name == "self_use_acceptance_verification_blocks_isolation_conflict"
    assert checks[3].passed is False
    assert "isolated" in checks[3].message


def test_verification_block_check_isolation_check_ignores_missing_scenarios(tmp_path: Path):
    req = _scenario_by_name("self_use_acceptance_verification_blocks")
    req["path"] = _sample_doc(
        """
```powershell
python scripts/self_use_verification.py
scripts/self_use_verification.bat
scripts/self_use_verification.sh
python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
scripts/self_use_verification.bat --skip-strict --skip-audit-strict --skip-trial-report-check
scripts/self_use_verification.sh --skip-strict --skip-audit-strict --skip-trial-report-check
```
""",
        tmp_path,
    )
    checks = matrix._check_verification_blocks([req])

    assert len(checks) == 4
    assert checks[0].name == "self_use_acceptance_verification_blocks-default"
    assert checks[0].passed is False
    assert "isolated" in checks[0].message
    assert checks[1].name == "self_use_acceptance_verification_blocks-quick"
    assert checks[1].passed is False
    assert "isolated" in checks[1].message
    assert checks[2].name == "self_use_acceptance_verification_blocks-review"
    assert checks[2].passed is False
    assert checks[3].name == "self_use_acceptance_verification_blocks_isolation_conflict"
    assert checks[3].passed is False
    assert "possible shared block overlap" in checks[3].message


def test_verification_block_check_passed_scenario_not_affected_by_missing_others(tmp_path: Path):
    req = _scenario_by_name("self_use_acceptance_verification_blocks")
    req["path"] = _sample_doc(
        """
```powershell
python scripts/self_use_verification.py
scripts/self_use_verification.bat
scripts/self_use_verification.sh
```
```powershell
python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
scripts/self_use_verification.bat --skip-strict --skip-audit-strict --skip-trial-report-check
scripts/self_use_verification.sh --skip-strict --skip-audit-strict --skip-trial-report-check
```
""",
        tmp_path,
    )
    checks = matrix._check_verification_blocks([req])

    assert len(checks) == 3
    assert checks[0].name == "self_use_acceptance_verification_blocks-default"
    assert checks[0].passed is True
    assert checks[1].name == "self_use_acceptance_verification_blocks-quick"
    assert checks[1].passed is True
    assert checks[2].name == "self_use_acceptance_verification_blocks-review"
    assert checks[2].passed is False


def test_verification_block_check_reports_unbalanced_fences(tmp_path: Path):
    doc = _sample_doc(
        """
```powershell
python scripts/self_use_verification.py
""".strip(),
        tmp_path,
    )
    checks = matrix._check_verification_blocks(_scenario_for(doc))

    assert len(checks) == 1
    assert checks[0].name == "self_use_acceptance_verification_blocks_fence_balance"
    assert checks[0].passed is False
    assert "unbalanced fenced code block count" in checks[0].message


def test_verification_block_check_reports_missing_tokens(tmp_path: Path):
    doc = _sample_doc(
        """
```powershell
python scripts/self_use_verification.py
scripts/self_use_verification.bat
```

```bash
./scripts/self_use_verification.sh
```
""",
        tmp_path,
    )
    checks = matrix._check_verification_blocks(_scenario_for(doc))

    assert len(checks) == 3
    assert checks[1].name == "self_use_acceptance_verification_blocks-quick"
    assert checks[1].passed is False
    assert checks[0].passed is True


def test_main_json_summary_counts_isolation_conflicts(tmp_path: Path, monkeypatch):
    entry_output = [
        matrix.CheckItem(
            name="start_web",
            path="start_web.bat",
            scope="batch",
            passed=True,
            message="help flags found",
        )
    ]
    doc_output = [
        matrix.CheckItem(
            name="doc_blocks-default",
            path="SELF_USE_ACCEPTANCE.md",
            scope="doc-block",
            passed=True,
            message="verification command blocks are present",
        ),
        matrix.CheckItem(
            name="doc_blocks_isolation_conflict",
            path="SELF_USE_ACCEPTANCE.md",
            scope="doc-block",
            passed=False,
            message="possible shared block overlap: block 0: default, quick",
        ),
    ]

    monkeypatch.setattr(matrix, "run_checks", lambda: (entry_output, doc_output))
    json_output = tmp_path / "self_use_entry_matrix_report.json"
    assert matrix.main(["--json-output", str(json_output)]) == 1

    payload = json.loads(json_output.read_text(encoding="utf-8"))
    assert payload["summary"]["doc_checks"]["isolation_conflicts"] == 1
