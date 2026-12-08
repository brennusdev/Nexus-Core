import re


def validate_password_policy(password: str) -> str | None:
    if len(password) < 12:
        return "A senha deve ter pelo menos 12 caracteres."
    if not re.search(r"[A-Z]", password):
        return "A senha deve conter ao menos uma letra maiúscula."
    if not re.search(r"[a-z]", password):
        return "A senha deve conter ao menos uma letra minúscula."
    if not re.search(r"\d", password):
        return "A senha deve conter ao menos um número."
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=]", password):
        return "A senha deve conter ao menos um caractere especial."
    return None
