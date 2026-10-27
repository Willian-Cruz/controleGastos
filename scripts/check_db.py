from pathlib import Path
import os
import sys

from sqlalchemy import create_engine, inspect, text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.database.connection import normalize_database_url


def main() -> int:
    raw_url = os.environ.get("DATABASE_URL", "").strip()
    if not raw_url:
        print("Defina DATABASE_URL antes de verificar a conexão.", file=sys.stderr)
        return 2

    engine = None
    try:
        database_url = normalize_database_url(raw_url)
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
        return 0
    except Exception as error:
        # Driver errors may contain connection details; keep CLI output secret-safe.
        print(
            f"Conexão PostgreSQL: FALHOU ({type(error).__name__}). "
            "Confira host, porta, banco, usuário, senha e SSL.",
            file=sys.stderr,
        )
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
