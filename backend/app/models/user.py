"""BankLens user model and role definitions."""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class UserRole(str, enum.Enum):
    """BankLens user roles.

    Permissions are additive:
        research_analyst < auditor < investigator < administrator
    """

    administrator = "administrator"
    investigator = "investigator"
    auditor = "auditor"
    research_analyst = "research_analyst"


class User(Base):
    """Registered BankLens user.

    Attributes:
        id: Unique user identifier (UUID).
        email: Login email, must be unique.
        hashed_password: Bcrypt-hashed password.
        full_name: Display name for the user.
        role: Assigned BankLens role.
        is_active: Whether the account is enabled.
        created_at: UTC timestamp of account creation.
        updated_at: UTC timestamp of last profile update.
    """

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="",
    )
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole),
        nullable=False,
        default=UserRole.investigator,
    )
    is_active: Mapped[bool] = mapped_column(
        default=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        """Return a string representation of the user."""
        return f"<User {self.email} ({self.role.value})>"
