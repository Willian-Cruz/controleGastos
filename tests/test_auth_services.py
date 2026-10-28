from contextlib import contextmanager
from types import SimpleNamespace

from app.security.passwords import hash_password
from app.services import auth_services


class FakeSession:
    def __init__(self, account):
        self.account = account

    def scalar(self, _statement):
        return self.account


def _fake_session_factory(account):
    @contextmanager
    def session_context():
        yield FakeSession(account)

    return session_context


def test_third_bad_password_locks_user(monkeypatch):
    account = SimpleNamespace(
        username="consulta",
        display_name="Consulta",
        password_hash=hash_password("uma-senha-valida-123"),
        role="user",
        failed_attempts=0,
        is_locked=False,
        must_change_password=True,
    )
    monkeypatch.setattr(
        auth_services, "system_session", _fake_session_factory(account)
    )

    first = auth_services.authenticate("consulta", "errada")
    second = auth_services.authenticate("consulta", "errada")
    third = auth_services.authenticate("consulta", "errada")

    assert first["attempts_left"] == 2
    assert second["attempts_left"] == 1
    assert third["locked"] is True
    assert account.failed_attempts == 3
    assert account.is_locked is True


def test_successful_login_resets_failed_attempts(monkeypatch):
    account = SimpleNamespace(
        username="consulta",
        display_name="Consulta",
        password_hash=hash_password("uma-senha-valida-123"),
        role="user",
        failed_attempts=2,
        is_locked=False,
        must_change_password=False,
    )
    monkeypatch.setattr(
        auth_services, "system_session", _fake_session_factory(account)
    )

    result = auth_services.authenticate("consulta", "uma-senha-valida-123")

    assert result["success"] is True
    assert account.failed_attempts == 0
