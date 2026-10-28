from datetime import date

import pytest

from app.services.auth_services import list_users
from app.services.transaction_services import (
    add_transaction,
    delete_transaction,
    update_transaction,
)


COMMON_USER = {"username": "consulta", "role": "user"}


def test_common_user_cannot_create_transactions():
    with pytest.raises(PermissionError):
        add_transaction(
            COMMON_USER,
            "Teste",
            10,
            "saida",
            "Outros",
            date.today(),
        )


def test_common_user_cannot_edit_or_delete_transactions():
    with pytest.raises(PermissionError):
        update_transaction(
            COMMON_USER,
            1,
            "Teste",
            10,
            "saida",
            "Outros",
            date.today(),
        )

    with pytest.raises(PermissionError):
        delete_transaction(COMMON_USER, 1)


def test_common_user_cannot_manage_accounts():
    with pytest.raises(PermissionError):
        list_users(COMMON_USER)
