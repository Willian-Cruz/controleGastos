import pytest

from app.security.passwords import (
    hash_password,
    next_failed_login_state,
    validate_new_password,
    verify_password,
)


def test_password_hash_verifies_without_storing_plaintext():
    password = "uma-senha-segura-123"
    stored_hash = hash_password(password)

    assert password not in stored_hash
    assert verify_password(password, stored_hash)
    assert not verify_password("senha-incorreta", stored_hash)


def test_new_password_requires_twelve_characters():
    with pytest.raises(ValueError):
        validate_new_password("curta")
    validate_new_password("senha-forte-123")


def test_third_failed_login_locks_account():
    assert next_failed_login_state(0) == (1, False)
    assert next_failed_login_state(1) == (2, False)
    assert next_failed_login_state(2) == (3, True)
