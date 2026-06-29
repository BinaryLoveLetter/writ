from pathlib import Path

from scripts.self_use_trial_report_check import (
    check_report_file,
    check_report_text,
    main,
)


def minimal_report(extra: str = "") -> str:
    return f"""# 自用真实写作小样本验收报告

## 基本信息

| 字段 | 值 |
| --- | --- |
| Provider | minimax |

## 运行前检查

| 检查项 | 结果 | 备注 |
| --- | --- | --- |
| 已备份数据目录 | 通过 | |

## 小样本配置

| 字段 | 值 |
| --- | --- |
| 目标章节数 | 3 |

## 执行结果

| 字段 | 值 |
| --- | --- |
| 实际生成章节数 | 3 |
| 正文是否写入本报告 | false |

## 问题清单

| 编号 | 级别 | 页面/功能 | 复现步骤 | 实际现象 | 期望结果 | 是否阻塞继续自用 |
| --- | --- | --- | --- | --- | --- | --- |

## 收工安全检查

- 未发现真实密钥。
- 报告保持 metadata-only。

{extra}
"""


def issue_codes(text: str) -> set[str]:
    return {issue.code for issue in check_report_text(text)}


def test_self_use_report_checker_accepts_metadata_only_report():
    assert check_report_text(minimal_report()) == []


def test_self_use_report_checker_accepts_template():
    template = Path("SELF_USE_TRIAL_REPORT_TEMPLATE.md").read_text(encoding="utf-8")
    assert check_report_text(template) == []


def test_self_use_report_checker_rejects_key_shaped_text():
    text = minimal_report("provider returned " + "sk-" + "live-secret-value-1234567890")

    assert "sensitive_text" in issue_codes(text)


def test_self_use_report_checker_rejects_forbidden_content_fields():
    text = minimal_report("evidence_text: chapter body should not be here")

    codes = issue_codes(text)

    assert "forbidden_field" in codes


def test_self_use_report_checker_rejects_content_included_true():
    text = minimal_report("| 正文是否写入本报告 | true |")

    assert "content_included_true" in issue_codes(text)


def test_self_use_report_checker_rejects_private_output_paths():
    text = minimal_report("exports/real-novel.txt")

    assert "private_file_path" in issue_codes(text)


def test_self_use_report_checker_cli_returns_nonzero_on_failure(tmp_path, capsys):
    report = tmp_path / "trial.md"
    report.write_text(
        minimal_report("Bearer " + "abcdefghijklmnopqrstuvwxyz"),
        encoding="utf-8",
    )

    assert main([str(report)]) == 1
    output = capsys.readouterr().out
    assert "FAIL" in output
    assert "sensitive_text" in output


def test_self_use_report_checker_cli_returns_zero_on_pass(tmp_path, capsys):
    report = tmp_path / "trial.md"
    report.write_text(minimal_report(), encoding="utf-8")

    assert main([str(report)]) == 0
    assert "PASS" in capsys.readouterr().out
