import base64
import hashlib
import hmac
import secrets
import struct
import time


def create_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def generate_code(secret: str, for_time: int | None = None) -> str:
    if for_time is None:
        for_time = int(time.time())
    counter = for_time // 30
    key = base64.b32decode(secret + "=" * ((8 - len(secret) % 8) % 8))
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    binary = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return f"{binary % 1000000:06d}"


def verify_code(secret: str, code: str) -> bool:
    if not code.isdigit() or len(code) != 6:
        return False
    now = int(time.time())
    return any(
        hmac.compare_digest(generate_code(secret, now + (step * 30)), code)
        for step in (-30, 0, 30)
    )
