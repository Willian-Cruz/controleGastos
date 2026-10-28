from getpass import getpass
from pathlib import Path
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.database.connection import get_database_url
from app.database.models import Usuario
from app.security.passwords import hash_password, validate_new_password


def main() -> int:
    engine = None
    try:
        password = getpass("Nova senha do administrador (mínimo 12 caracteres): ")
        confirmation = getpass("Confirme a nova senha: ")
        if password != confirmation:
            print("As senhas não conferem.", file=sys.stderr)
            return 2
        validate_new_password(password)

        engine = create_engine(get_database_url(), pool_pre_ping=True)
        with Session(engine) as session, session.begin():
            admin = session.get(Usuario, "admin")
            if admin is None:
                print("Conta admin não encontrada. Execute scripts/init_db.py primeiro.")
                return 1
            admin.password_hash = hash_password(password)
            admin.failed_attempts = 0
            admin.is_locked = False
            admin.must_change_password = False
        print("Senha do administrador redefinida e conta desbloqueada.")
        return 0
    except (RuntimeError, ValueError) as error:
        print(f"Não foi possível redefinir a senha: {error}", file=sys.stderr)
        return 1
    except Exception as error:
        print(
            f"Falha ao redefinir a senha ({type(error).__name__}). "
            "Confira a conexão e as permissões do banco.",
            file=sys.stderr,
        )
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
