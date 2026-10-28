from pathlib import Path
import sys

from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.database.connection import get_database_url
from app.database.bootstrap import initialize_schema


def main() -> int:
    try:
        database_url = get_database_url()
    except (RuntimeError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 2

    engine = None
    try:
        engine = create_engine(database_url, pool_pre_ping=True)
        initialize_schema(engine)

        with engine.connect() as connection:
            connection.execute(text("SELECT 1")).scalar_one()

        print("Banco PostgreSQL inicializado; tabela e RLS estão prontos.")
        print(
            "Se este for o primeiro acesso, entre como admin "
            "e troque a senha inicial."
        )
        return 0
    except Exception as error:
        # Database exceptions can include connection metadata; avoid echoing it.
        print(
            f"Falha ao inicializar o banco ({type(error).__name__}). "
            "Confira DATABASE_URL ou .streamlit/secrets.toml e "
            "as permissões do usuário.",
            file=sys.stderr,
        )
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
