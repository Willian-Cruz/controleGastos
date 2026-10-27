from pathlib import Path
import os
import sys

from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.database.connection import normalize_database_url
from app.database.models import Base
from app.database.security import apply_row_level_security


def main() -> int:
    raw_url = os.environ.get("DATABASE_URL", "").strip()
    if not raw_url:
        print("Defina DATABASE_URL antes de inicializar o banco.", file=sys.stderr)
        return 2

    engine = None
    try:
        database_url = normalize_database_url(raw_url)
        engine = create_engine(database_url, pool_pre_ping=True)
        Base.metadata.create_all(bind=engine)
        apply_row_level_security(engine)

        with engine.connect() as connection:
            connection.execute(text("SELECT 1")).scalar_one()

        print("Banco PostgreSQL inicializado; tabela e RLS estão prontos.")
        return 0
    except Exception as error:
        # Database exceptions can include connection metadata; avoid echoing it.
        print(
            f"Falha ao inicializar o banco ({type(error).__name__}). "
            "Confira a configuração PostgreSQL e as permissões do usuário.",
            file=sys.stderr,
        )
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
