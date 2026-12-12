import pytest

from web.api.routes import references


def _request(host, token=""):
    return type(
        "Request",
        (),
        {
            "headers": {"Authorization": f"Bearer {token}"} if token else {},
            "client": type("Client", (), {"host": host})(),
        },
    )()


def test_reference_admin_allows_local_development_without_tokens(monkeypatch):
    monkeypatch.setattr(references, "ADMIN_TOKEN", "")
    monkeypatch.setenv("AUTH_TOKEN", "")

    references.require_reference_admin(_request("127.0.0.1"))

    with pytest.raises(Exception) as error:
        references.require_reference_admin(_request("203.0.113.20"))
    assert "管理员" in str(error.value)


def test_reference_admin_keeps_token_check_in_authenticated_mode(monkeypatch):
    monkeypatch.setattr(references, "ADMIN_TOKEN", "admin-token")
    monkeypatch.setenv("AUTH_TOKEN", "auth-token")

    references.require_reference_admin(_request("127.0.0.1", "admin-token"))

    with pytest.raises(Exception) as error:
        references.require_reference_admin(_request("127.0.0.1", "auth-token"))
    assert "管理员" in str(error.value)
