import base64
import hashlib

from cryptography.fernet import Fernet

import App.core.config as config


def _cipher() -> Fernet:
    key = base64.urlsafe_b64encode(hashlib.sha256(config.SECRET_KEY.encode("utf-8")).digest())
    return Fernet(key)


def encrypt_token(token: str) -> str:
    return _cipher().encrypt(token.encode("utf-8")).decode("ascii")


def decrypt_token(token: str) -> str:
    return _cipher().decrypt(token.encode("ascii")).decode("utf-8")
