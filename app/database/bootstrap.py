import hashlib
import os
import re
import secrets

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.database.models import Base, Usuario
from app.database.security import apply_row_level_security
from app.security.passwords import hash_password


def ensure_initial_admin(engine: Engine) -> None:
    initial_password = os.environ.get("ADMIN_INITIAL_PASSWORD") or "admin123"
    if len(initial_password) > 1024:
        raise ValueError("ADMIN_INITIAL_PASSWORD é muito longa.")
    with Session(engine) as session, session.begin():
        admin = session.get(Usuario, "admin")
        if admin is None:
            session.add(
                Usuario(
                    username="admin",
                    display_name="Administrador",
                    password_hash=hash_password(initial_password),
                    role="admin",
                    failed_attempts=0,
                    is_locked=False,
                    must_change_password=True,
                )
            )
        else:
            admin.role = "admin"


def _legacy_username(old_username: str) -> tuple[str, str]:
    if old_username == "profile_1":
        return "admin", "Administrador"
    if old_username == "profile_2":
        return "usuario", "Usuário migrado"

    clean = old_username.strip().lower()
    if clean and len(clean) <= 255 and re.fullmatch(r"[a-z0-9_.-]+", clean):
        return clean, f"Dados migrados ({clean})"

    suffix = hashlib.sha256(old_username.encode("utf-8")).hexdigest()[:32]
    return f"migrado_{suffix}", "Dados migrados"


def migrate_legacy_profiles(engine: Engine) -> None:
    """Move profile_1/profile_2 records into login accounts and adds the FK."""
    with engine.begin() as connection:
        # Older installations force RLS and hide legacy rows without a user context.
        connection.exec_driver_sql("ALTER TABLE transacoes DISABLE ROW LEVEL SECURITY")
        owners = connection.execute(
            text("SELECT DISTINCT user_id FROM transacoes")
        ).scalars().all()

        for old_username in owners:
            target_username, display_name = _legacy_username(str(old_username))
            if target_username != old_username:
                connection.execute(
                    text("UPDATE transacoes SET user_id = :target WHERE user_id = :old"),
                    {"target": target_username, "old": old_username},
                )

            exists = connection.execute(
                select(Usuario.username).where(Usuario.username == target_username)
            ).scalar_one_or_none()
            if exists is None:
                connection.execute(
                    pg_insert(Usuario)
                    .values(
                        username=target_username,
                        display_name=display_name[:100],
                        password_hash=hash_password(secrets.token_urlsafe(32)),
                        role="user",
                        failed_attempts=3,
                        is_locked=True,
                        must_change_password=True,
                    )
                    .on_conflict_do_nothing(index_elements=[Usuario.username])
                )

        has_foreign_key = connection.execute(
            text(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM pg_constraint
                    WHERE conrelid = 'transacoes'::regclass
                      AND conname = 'fk_transacoes_usuario'
                )
                """
            )
        ).scalar_one()
        if not has_foreign_key:
            connection.exec_driver_sql(
                """
                ALTER TABLE transacoes
                ADD CONSTRAINT fk_transacoes_usuario
                FOREIGN KEY (user_id) REFERENCES usuarios(username)
                ON UPDATE CASCADE ON DELETE RESTRICT
                """
            )


def initialize_schema(engine: Engine) -> None:
    Base.metadata.create_all(bind=engine)
    ensure_initial_admin(engine)
    migrate_legacy_profiles(engine)
    apply_row_level_security(engine)
