from pathlib import Path
import sys

from sqlalchemy import create_engine, inspect, text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.database.connection import get_database_url


def main() -> int:
    try:
        database_url = get_database_url()
    except (RuntimeError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 2

    engine = None
    try:
        engine = create_engine(database_url, pool_pre_ping=True)
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar_one()
            if result != 1:
                raise RuntimeError("A consulta SELECT 1 retornou um resultado inesperado.")

        print("Conexão PostgreSQL: OK (SELECT 1).")
        if not inspect(engine).has_table("transacoes"):
            print(
                "A tabela transacoes ainda não existe. "
                "Execute python scripts/init_db.py."
            )
            return 1

        print("Tabela transacoes: OK.")
        if not inspect(engine).has_table("usuarios"):
            print(
                "Tabela usuarios ainda não existe. "
                "Execute python scripts/init_db.py."
            )
            return 1
        print("Tabela usuarios: OK.")

        with engine.connect() as connection:
            policy_enabled = connection.execute(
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
        if not policy_enabled:
            print("Política de acesso por papel não está configurada.")
            return 1
        print("Política RLS por usuário e papel: OK.")
        return 0
    except Exception as error:
        # Driver errors may contain connection details; keep CLI output secret-safe.
        print(
            f"Conexão PostgreSQL: FALHOU ({type(error).__name__}). "
            "Confira DATABASE_URL ou .streamlit/secrets.toml, host, banco, "
            "senha e SSL.",
            file=sys.stderr,
        )
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
