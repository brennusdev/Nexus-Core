# ====================================================================
# CORRECAO: user.py - Import corrigido para case-sensitive
# MOTIVO: O import original usava "app.core.database" (minusculo),
#         mas o pacote correto e "App.core.database" (maiusculo).
#         No Windows nao da erro (case-insensitive), mas no Linux
#         (Docker/producao) quebra com ModuleNotFoundError.
# ====================================================================
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text

# CORRECAO: "app.core.database" -> "App.core.database"
# MOTIVO: Case-sensitive! "App" com A maiusculo, nao "app" com minusculo.
from App.core.database import Base


class User(Base):
    """
    Modelo de Usuario do Nexus Core.
    Mapeia a tabela 'users' no banco PostgreSQL.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    email_verified = Column(Boolean, nullable=False, default=False)
    avatar_url = Column(String(500), nullable=True)
    bio = Column(Text, nullable=True)
    totp_secret = Column(String(64), nullable=True)
    totp_enabled = Column(Boolean, nullable=False, default=False)
    email_mfa_enabled = Column(Boolean, nullable=False, default=False)
    email_mfa_code_hash = Column(String(64), nullable=True)
    email_mfa_code_expires_at = Column(DateTime, nullable=True)
    email_mfa_code_sent_at = Column(DateTime, nullable=True)
    email_mfa_code_attempts = Column(Integer, nullable=False, default=0)
    failed_login_attempts = Column(Integer, nullable=False, default=0)
    locked_until = Column(DateTime, nullable=True)
    password_changed_at = Column(DateTime, nullable=True)
    password_expires_at = Column(DateTime, nullable=True)
    last_login_at = Column(DateTime, nullable=True)
    last_login_ip = Column(String(100), nullable=True)
    is_admin = Column(Boolean, nullable=False, default=False)
    deleted_at = Column(DateTime, nullable=True)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
    )
