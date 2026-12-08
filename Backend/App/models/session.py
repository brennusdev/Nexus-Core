from datetime import datetime, timezone
import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from App.core.database import Base


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(String(64), unique=True, nullable=False, default=lambda: uuid.uuid4().hex)
    user_agent = Column(String(512), nullable=True)
    ip_address = Column(String(100), nullable=True)
    revoked = Column(Integer, nullable=False, default=0)
    refresh_token_hash = Column(String(64), nullable=True)
    refresh_expires_at = Column(DateTime, nullable=True)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )
    expires_at = Column(DateTime, nullable=False)
