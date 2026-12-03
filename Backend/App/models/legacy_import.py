from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint

from App.core.database import Base


class LegacyImport(Base):
    __tablename__ = "legacy_imports"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "client_id",
            "resource",
            name="uq_legacy_import_user_client_resource",
        ),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(String(36), nullable=False)
    resource = Column(String(20), nullable=False)
    imported_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )
