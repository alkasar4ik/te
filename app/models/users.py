
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class UserRole:
    CLIENT = "client"
    MASTER = "master"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )

    phone: Mapped[str] = mapped_column(
        String(25), nullable=False
    )

    full_name: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(25), nullable=False, default=UserRole.CLIENT
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True
    )

    telegram_id: Mapped[str | None] = mapped_column(
        String(50), nullable=True, default=None
    )

    telegram_link_code: Mapped[str | None] = mapped_column(
        String(10), nullable=True, default=None
    )

    telegram_link_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
