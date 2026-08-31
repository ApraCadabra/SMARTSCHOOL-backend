"""Role and permission persistence models."""

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User

BIGINT = BigInteger().with_variant(Integer, "sqlite")


class PermissionMatrix(Base):
    """Many-to-many assignment of permissions to roles."""

    __tablename__ = "permission_matrix"

    role_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("roles.role_id", ondelete="CASCADE"),
        primary_key=True,
    )
    permission_id: Mapped[int] = mapped_column(
        BIGINT,
        ForeignKey("permissions.permission_id", ondelete="CASCADE"),
        primary_key=True,
    )


class Role(Base):
    __tablename__ = "roles"
    __table_args__ = (UniqueConstraint("name", name="uq_roles_name"),)

    role_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    color: Mapped[str] = mapped_column(
        String(7), nullable=False, server_default="#2E7D32", default="#2E7D32"
    )

    permissions: Mapped[list["Permission"]] = relationship(
        secondary="permission_matrix",
        back_populates="roles",
        lazy="selectin",
    )
    users: Mapped[list["User"]] = relationship(back_populates="role")


class Permission(Base):
    __tablename__ = "permissions"
    __table_args__ = (UniqueConstraint("name", name="uq_permissions_name"),)

    permission_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    roles: Mapped[list[Role]] = relationship(
        secondary="permission_matrix",
        back_populates="permissions",
    )
