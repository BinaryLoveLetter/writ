import pytest

import llm_client
from web.api.routes import api_config
from web.api.services import custom_api


@pytest.mark.asyncio
async def test_explicit_llm_client_can_bypass_aios_delegate(monkeypatch):
    captured = {}

    async def fake_acompletion(**kwargs):
        captured.update(kwargs)

        class Message:
            content = "OK"

        class Choice:
            message = Message()

        class Response:
            choices = [Choice()]

        return Response()

    monkeypatch.setattr(
        llm_client,
        "_aios_mimo_delegate_config",
        lambda: {
            "api_key": "delegate-key",
            "base_url": "https://delegate.example/v1",
            "model": "delegate-model",
        },
    )
    monkeypatch.setattr(llm_client, "acompletion", fake_acompletion)

    client = llm_client.LLMClient(
        api_key="deepseek-test-key",
        model="deepseek-chat",
        base_url="https://api.deepseek.com/v1",
    )
    await client.async_generate_text("hello", max_tokens=5)

    assert captured["model"] == "deepseek-chat"
    assert captured["api_key"] == "deepseek-test-key"
    assert captured["api_base"] == "https://api.deepseek.com/v1"


def test_admin_guard_allows_only_local_development_without_tokens(monkeypatch):
    monkeypatch.setattr(api_config, "ADMIN_TOKEN", "")
    monkeypatch.setenv("AUTH_TOKEN", "")

    local_request = type(
        "Request",
        (),
        {"headers": {}, "client": type("Client", (), {"host": "127.0.0.1"})()},
    )()
    remote_request = type(
        "Request",
        (),
        {"headers": {}, "client": type("Client", (), {"host": "203.0.113.10"})()},
    )()

    api_config._verify_admin(local_request)
    with pytest.raises(Exception) as error:
        api_config._verify_admin(remote_request)
    assert "管理员" in str(error.value)


def test_local_custom_api_save_writes_redacted_config(tmp_path, monkeypatch):
    config_file = tmp_path / ".env.local"
    monkeypatch.setattr(api_config, "CONFIG_FILE", config_file)
    monkeypatch.setattr(api_config, "ADMIN_TOKEN", "")
    request = type(
        "Request",
        (),
        {"client": type("Client", (), {"host": "127.0.0.1"})()},
    )()
    body = custom_api.APITestRequest(
        api_key="deepseek-test-key",
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
    )

    result = custom_api.save_config(body, request)

    assert result["success"] is True
    assert result["data"]["provider"] == "deepseek"
    assert "api_key" not in result["data"]
    saved = config_file.read_text(encoding="utf-8")
    assert "LLM_PROVIDER=deepseek" in saved
    assert "LLM_MODEL=deepseek-chat" in saved


def test_deepseek_test_normalizes_base_url_and_default_model(monkeypatch):
    captured = {}

    class FakeLLMClient:
        def __init__(self, **kwargs):
            captured["client"] = kwargs

        async def async_generate_text(self, **kwargs):
            captured["request"] = kwargs
            return "OK"

    monkeypatch.setattr(custom_api, "LLMClient", FakeLLMClient)
    result = __import__("asyncio").run(
        custom_api.test_connection(
            custom_api.APITestRequest(
                api_key="deepseek-test-key",
                base_url="https://api.deepseek.com",
                model=None,
            )
        )
    )

    assert result["success"] is True
    assert captured["client"]["base_url"] == "https://api.deepseek.com/v1"
    assert captured["client"]["model"] == "deepseek/deepseek-chat"


def test_explicit_provider_config_disables_aios_delegate_by_default():
    client = llm_client.LLMClient(
        api_key="deepseek-test-key",
        model="deepseek-chat",
        base_url="https://api.deepseek.com/v1",
    )

    assert client.allow_aios_delegate is False
