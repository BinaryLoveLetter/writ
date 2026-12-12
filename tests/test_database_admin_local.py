import pytest

from web.api.routes import db_management


def _request(host, token=""):
    return type(
        "Request",
        (),
        {
            "headers": {"Authorization": f"Bearer {token}"} if token else {},
            "client": type("Client", (), {"host": host})(),
        },
    )()


def test_database_admin_allows_local_development_without_tokens(monkeypatch):
    monkeypatch.setattr(db_management, "ADMIN_TOKEN", "")
    monkeypatch.setenv("AUTH_TOKEN", "")

    db_management._verify_admin(_request("127.0.0.1"))

    with pytest.raises(Exception) as error:
        db_management._verify_admin(_request("203.0.113.30"))
    assert "管理员" in str(error.value)


def test_database_admin_keeps_token_check_in_authenticated_mode(monkeypatch):
    monkeypatch.setattr(db_management, "ADMIN_TOKEN", "admin-token")
    monkeypatch.setenv("AUTH_TOKEN", "auth-token")

    db_management._verify_admin(_request("127.0.0.1", "admin-token"))

    with pytest.raises(Exception) as error:
        db_management._verify_admin(_request("127.0.0.1", "auth-token"))
    assert "管理员" in str(error.value)
