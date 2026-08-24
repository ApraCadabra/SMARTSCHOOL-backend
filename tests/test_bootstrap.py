"""Initial-administrator bootstrap tests."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import PERMISSION_CATALOG
from app.core.exceptions import ConflictError
from app.models.rbac import Permission, PermissionMatrix
from app.services.bootstrap import BootstrapService


@pytest.mark.anyio
async def test_initial_admin_receives_complete_permission_catalog(
    db_session: AsyncSession,
) -> None:
    service = BootstrapService(db_session)
    admin = await service.create_initial_admin(
        email="FIRST.ADMIN@EXAMPLE.COM",
        name="First Admin",
        password="a secure bootstrap password",
    )
    await db_session.commit()

    permission_count = await db_session.scalar(select(func.count(Permission.permission_id)))
    assignment_count = await db_session.scalar(select(func.count()).select_from(PermissionMatrix))
    assert admin.email == "first.admin@example.com"
    assert permission_count == len(PERMISSION_CATALOG)
    assert assignment_count == len(PERMISSION_CATALOG)

    with pytest.raises(ConflictError, match="disabled"):
        await service.create_initial_admin(
            email="second@example.com",
            name="Second Admin",
            password="another secure password",
        )
