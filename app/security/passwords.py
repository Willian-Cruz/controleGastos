import hashlib
import hmac
import secrets


PASSWORD_SCHEME = "pbkdf2_sha256"
PASSWORD_ITERATIONS = 600_000
MIN_PASSWORD_LENGTH = 12
MAX_LOGIN_ATTEMPTS = 3


def hash_password(password: str) -> str:
    if not isinstance(password, str) or not password:
        raise ValueError("A senha não pode ficar vazia.")

    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return f"{PASSWORD_SCHEME}${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False
    if len(password) > 1024:
        return False

    try:
        scheme, iterations_text, salt_hex, digest_hex = stored_hash.split("$", 3)
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (TypeError, ValueError):
        return False

    if (
        scheme != PASSWORD_SCHEME
        or not 100_000 <= iterations <= 2_000_000
        or len(salt) < 16
        or len(expected) != 32
    ):
        return False

    actual = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(actual, expected)


def validate_new_password(password: str) -> None:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"A senha deve ter pelo menos {MIN_PASSWORD_LENGTH} caracteres."
        )
    if len(password) > 1024:
        raise ValueError("A senha é muito longa.")


def next_failed_login_state(failed_attempts: int) -> tuple[int, bool]:
    attempts = min(max(int(failed_attempts), 0) + 1, MAX_LOGIN_ATTEMPTS)
    return attempts, attempts >= MAX_LOGIN_ATTEMPTS
