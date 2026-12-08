# ====================================================================
# NEXUS CORE - Schemas Pydantic de Usuario / Autenticacao
# ====================================================================
# Responsabilidade: validar payloads de entrada e formatar respostas.
# MOTIVO: A API nunca deve aceitar/retornar o model SQLAlchemy direto
#         (exporia a coluna 'password'). Schemas separam as camadas.
# ====================================================================
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---------- Entrada (request bodies) ----------

class UserRegister(BaseModel):
    """Payload de POST /auth/register."""
    name: str = Field(min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(min_length=6, max_length=255)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("A senha deve ter no maximo 72 bytes em UTF-8.")
        return value


class UserLogin(BaseModel):
    """Payload de POST /auth/login."""
    email: EmailStr
    password: str = Field(min_length=1)
    totp_code: str | None = Field(default=None, min_length=6, max_length=6)
    email_code: str | None = Field(default=None, min_length=6, max_length=6)
    recovery_code: str | None = Field(default=None, min_length=10, max_length=32)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("A senha deve ter no maximo 72 bytes em UTF-8.")
        return value


class UserProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=100)
    avatar_url: str | None = Field(default=None, max_length=500)
    bio: str | None = Field(default=None, max_length=2000)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=6, max_length=255)

    @field_validator("new_password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("A senha deve ter no maximo 72 bytes em UTF-8.")
        return value


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=32)
    new_password: str = Field(min_length=6, max_length=255)

    @field_validator("new_password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("A senha deve ter no maximo 72 bytes em UTF-8.")
        return value


class EmailConfirmation(BaseModel):
    token: str = Field(min_length=32)

class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=32)


class AccountDelete(BaseModel):
    password: str = Field(min_length=1)


class TotpEnable(BaseModel):
    code: str = Field(min_length=6, max_length=6)


class EmailMfaDisable(BaseModel):
    current_password: str = Field(min_length=1)
    totp_code: str | None = Field(default=None, min_length=6, max_length=6)


class RecoveryCodesRequest(BaseModel):
    current_password: str = Field(min_length=1)


# ---------- Saida (responses) ----------

class UserOut(BaseModel):
    """Dados seguros do usuario (NUNCA expoe o hash da senha)."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    email_verified: bool
    avatar_url: str | None = None
    bio: str | None = None
    totp_enabled: bool
    email_mfa_enabled: bool
    password_expires_at: datetime | None = None
    is_admin: bool = False
    deleted_at: datetime | None = None
    created_at: datetime


class Token(BaseModel):
    """Resposta de login e renovacao de tokens."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut
