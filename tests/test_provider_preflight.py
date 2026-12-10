import pytest

from web.api.services.provider_preflight import (
    classify_provider_error,
    run_provider_preflight,
)


def test_classify_provider_error_quota():
    result = classify_provider_error("Token Plan 用量上限已达，请充值后重试")

    assert result["category"] == "quota_exceeded"
    assert result["retryable"] is False


def test_classify_provider_error_auth_and_redacts_key():
    result = classify_provider_error(
        "401 invalid api key = testsecrettoken123456789"
    )

    assert result["category"] == "auth_failed"
    assert "testsecrettoken" not in result["error_hint"]
    assert "[REDACTED]" in result["error_hint"]


def test_classify_provider_error_model_not_found():
    result = classify_provider_error("404 model_not_found: model does not exist")

    assert result["category"] == "model_not_found"
    assert result["retryable"] is False


@pytest.mark.asyncio
async def test_run_provider_preflight_uses_minimal_existing_router_call():
    captured = {}

    class FakeClient:
        model = "test-model"
        base_url = "https://example.test/v1"

    class FakeRouter:
        def get_client(self, task_type):
            captured["get_client_task_type"] = task_type
            return FakeClient()

        def get_parallel_info(self):
            return {"enabled": False}

        async def async_generate_text(self, task_type, prompt, **kwargs):
            captured["task_type"] = task_type
            captured["prompt"] = prompt
            captured["kwargs"] = kwargs
            return "OK"

    result = await run_provider_preflight(
        router=FakeRouter(),
        task_type="generation",
        timeout_seconds=7,
    )

    assert result["success"] is True
    assert result["category"] == "ok"
    assert result["model"] == "test-model"
    assert result["has_base_url"] is True
    assert captured["task_type"] == "generation"
    assert captured["kwargs"]["max_tokens"] == 8
    assert captured["kwargs"]["retry_count"] == 1
    assert captured["kwargs"]["timeout"] == 7


@pytest.mark.asyncio
async def test_run_provider_preflight_returns_sanitized_failure():
    class FakeClient:
        model = "test-model"
        base_url = ""

    class FakeRouter:
        def get_client(self, task_type):
            return FakeClient()

        def get_parallel_info(self):
            return {"enabled": False}

        async def async_generate_text(self, task_type, prompt, **kwargs):
            raise RuntimeError("401 invalid api key = testsecrettoken123456789")

    result = await run_provider_preflight(router=FakeRouter())

    assert result["success"] is False
    assert result["category"] == "auth_failed"
    assert "testsecrettoken" not in result["error_hint"]
    assert "[REDACTED]" in result["error_hint"]
