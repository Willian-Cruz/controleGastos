import os

import pytest
from sqlalchemy import create_engine, inspect, text

from app.database.connection import get_database_url, normalize_database_url


def test_normalize_postgres_url():
    assert (
        normalize_database_url("postgresql://localhost/controle_gastos")
        == "postgresql+psycopg://localhost/controle_gastos"
    )


def test_reject_non_postgres_url():
    with pytest.raises(ValueError):
        normalize_database_url("sqlite:///controle_gastos.db")


def test_database_url_reads_environment_variable_first(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://test_user:test_password@localhost/test_db"
    )
    assert get_database_url() == (
        "postgresql+psycopg://test_user:test_password@localhost/test_db"
    )


@pytest.fixture(scope="module")
def postgres_engine():
    raw_url = os.environ.get("DATABASE_URL", "").strip()
    if not raw_url:
        try:
            raw_url = get_database_url()
        except RuntimeError:
            pytest.skip(
                "Configure DATABASE_URL ou .streamlit/secrets.toml para integração."
            )
    engine = create_engine(normalize_database_url(raw_url), pool_pre_ping=True)
    yield engine
    engine.dispose()


def test_postgres_connection_executes_select_one(postgres_engine):
    with postgres_engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1


def test_transactions_table_and_row_security_exist(postgres_engine):
    assert inspect(postgres_engine).has_table("transacoes")
    assert inspect(postgres_engine).has_table("usuarios")
    with postgres_engine.connect() as connection:
        row_security = connection.execute(
            text(
                """
                SELECT relrowsecurity AND relforcerowsecurity
                FROM pg_class
                WHERE oid = to_regclass('transacoes')
                """
            )
        ).scalar_one()
    assert row_security is True


def test_role_aware_row_security_policy_exists(postgres_engine):
    with postgres_engine.connect() as connection:
        policy_exists = connection.execute(
            text(
                """
                SELECT EXISTS (
                    SELECT 1 FROM pg_policies
                    WHERE tablename = 'transacoes'
                      AND policyname = 'transacoes_por_usuario'
                      AND qual LIKE '%app.user_role%'
                )
                """
            )
        ).scalar_one()
    assert policy_exists is True
