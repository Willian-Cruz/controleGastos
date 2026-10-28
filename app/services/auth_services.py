import re

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.database.connection import system_session
from app.database.models import Usuario
from app.security.passwords import (
    hash_password,
    next_failed_login_state,
    validate_new_password,
    verify_password,
)


USERNAME_PATTERN = re.compile(r"^[a-z0-9_.-]{3,40}$")


def normalize_username(username: str) -> str:
    return str(username or "").strip().lower()


def _require_admin(user: dict) -> None:
    if not user or user.get("role") != "admin":
        raise PermissionError("Esta ação exige o perfil Administrador.")


def authenticate(username: str, password: str) -> dict:
    normalized = normalize_username(username)
    if not normalized or len(normalized) > 255 or not isinstance(password, str):
        return {"success": False, "locked": False, "attempts_left": None}

    with system_session() as session:
        account = session.scalar(
            select(Usuario)
            .where(Usuario.username == normalized)
            .with_for_update()
        )
        if account is None:
            return {"success": False, "locked": False, "attempts_left": None}
        if account.is_locked:
            return {"success": False, "locked": True, "attempts_left": 0}

        if verify_password(password, account.password_hash):
            account.failed_attempts = 0
            return {
                "success": True,
                "user": {
                    "username": account.username,
                    "display_name": account.display_name,
                    "role": account.role,
                    "must_change_password": account.must_change_password,
                },
            }

        account.failed_attempts, locked = next_failed_login_state(
            account.failed_attempts
        )
        account.is_locked = locked
        return {
            "success": False,
            "locked": locked,
            "attempts_left": max(3 - account.failed_attempts, 0),
        }


def create_user(admin: dict, username: str, display_name: str, password: str) -> None:
    _require_admin(admin)
    normalized = normalize_username(username)
    name = str(display_name or "").strip()
    if not USERNAME_PATTERN.fullmatch(normalized):
        raise ValueError(
            "O usuário deve ter de 3 a 40 caracteres: letras, números, ponto, hífen ou _."
        )
    if not name or len(name) > 100:
        raise ValueError("Informe um nome com até 100 caracteres.")
    validate_new_password(password)

    try:
        with system_session() as session:
            if session.get(Usuario, normalized) is not None:
                raise ValueError("Já existe uma conta com esse nome de usuário.")
            common_count = session.scalar(
                select(func.count())
                .select_from(Usuario)
                .where(Usuario.role == "user")
            )
            if common_count:
                raise ValueError(
                    "O projeto está limitado a duas contas: admin e um usuário comum."
                )
            session.add(
                Usuario(
                    username=normalized,
                    display_name=name,
                    password_hash=hash_password(password),
                    role="user",
                    failed_attempts=0,
                    is_locked=False,
                    must_change_password=True,
                )
            )
    except IntegrityError as error:
        raise ValueError("Já existe uma conta com esse nome de usuário.") from error


def list_users(admin: dict) -> list[dict]:
    _require_admin(admin)
    with system_session() as session:
        accounts = session.scalars(
            select(Usuario).order_by(Usuario.role, Usuario.username)
        ).all()
        return [
            {
                "username": account.username,
                "display_name": account.display_name,
                "role": account.role,
                "is_locked": account.is_locked,
                "must_change_password": account.must_change_password,
            }
            for account in accounts
        ]


def reset_user_password(
    admin: dict, username: str, new_password: str
) -> bool:
    _require_admin(admin)
    normalized = normalize_username(username)
    if normalized == "admin":
        raise ValueError("Use scripts/reset_admin.py para recuperar o administrador.")
    validate_new_password(new_password)

    with system_session() as session:
        account = session.get(Usuario, normalized)
        if account is None:
            return False
        account.password_hash = hash_password(new_password)
        account.failed_attempts = 0
        account.is_locked = False
        account.must_change_password = True
    return True


def change_password(
    user: dict,
    new_password: str,
    current_password: str | None = None,
    forced: bool = False,
) -> None:
    if not user or user.get("role") not in {"admin", "user"}:
        raise PermissionError("É necessário entrar na conta para alterar a senha.")
    validate_new_password(new_password)

    with system_session() as session:
        account = session.get(Usuario, user["username"])
        if account is None or account.is_locked:
            raise PermissionError("A conta não está disponível.")
        if not forced and not verify_password(current_password or "", account.password_hash):
            raise ValueError("A senha atual está incorreta.")
        account.password_hash = hash_password(new_password)
        account.failed_attempts = 0
        account.is_locked = False
        account.must_change_password = False
