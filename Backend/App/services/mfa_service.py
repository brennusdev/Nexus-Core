import hashlib
import hmac
import secrets

import App.core.config as config


_RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def create_email_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_email_code(user_id: int, code: str) -> str:
    value = f"{user_id}:{code}".encode("utf-8")
    return hmac.new(config.SECRET_KEY.encode("utf-8"), value, hashlib.sha256).hexdigest()


def verify_email_code(user_id: int, code: str, expected_hash: str) -> bool:
    return hmac.compare_digest(hash_email_code(user_id, code), expected_hash)


def create_recovery_code() -> str:
    value = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(12))
    return f"{value[:6]}-{value[6:]}"


def hash_recovery_code(user_id: int, code: str) -> str:
    normalized = code.replace("-", "").replace(" ", "").upper()
    value = f"{user_id}:{normalized}".encode("utf-8")
    return hmac.new(config.SECRET_KEY.encode("utf-8"), value, hashlib.sha256).hexdigest()
