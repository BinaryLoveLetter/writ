"""参考模式的兼容规则不依赖数据库或外部模型。"""

import importlib

import pytest


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, []),
        ("", []),
        (" a, b,a, ,c,d ", ["a", "b", "c"]),
        ([" a ", "", "a", "b"], ["a", "b"]),
    ],
)
def test_reference_ids_are_normalized(value, expected):
    policy = importlib.import_module("web.api.services.reference_policy")
    assert policy.normalize_reference_ids(value) == expected


@pytest.mark.parametrize(
    ("mode", "ids", "expected"),
    [
        (None, None, "auto"),
        ("", "", "auto"),
        (None, "selected", "manual"),
        ("", ["selected"], "manual"),
        ("auto", ["selected"], "auto"),
        ("manual", [], "manual"),
        ("off", ["selected"], "off"),
    ],
)
def test_reference_mode_preserves_explicit_choice_and_legacy_selection(mode, ids, expected):
    policy = importlib.import_module("web.api.services.reference_policy")
    assert policy.resolve_reference_mode(mode, ids) == expected


def test_unknown_reference_mode_does_not_silently_enable_external_references():
    policy = importlib.import_module("web.api.services.reference_policy")
    with pytest.raises(ValueError, match="参考模式"):
        policy.resolve_reference_mode("typo", [])
