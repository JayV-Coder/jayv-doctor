"""Políticas da Organização (#49). Quem muda confere de novo no banco (`set_require_mfa`,
`set_export_policy`): Owner ou Admin com MFA; a auditoria de `tenants` registra a mudança."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from aid_api.core.auth import Claims
from aid_api.core.db import translated_tx
from aid_api.core.errors import ApiError
from aid_api.policies.schemas import Policies, PolicyChange

ERRORS = {
    "42501": lambda: ApiError(
        403, "forbidden", "Só o Owner ou o Admin, com MFA, mudam as políticas."
    ),
    "23514": lambda: ApiError(422, "validation_error", "A lista precisa do Owner."),
}
COLUMNS = "require_mfa, raw_log_download_roles, report_download_roles"


class PolicyRepository:
    def __init__(self, engine: AsyncEngine | None = None) -> None:
        self.engine = engine

    async def get(self, claims: Claims) -> Policies:
        async with translated_tx(claims, ERRORS, self.engine) as connection:
            return await self.read(connection)

    async def update(self, claims: Claims, change: PolicyChange) -> Policies:
        async with translated_tx(claims, ERRORS, self.engine) as connection:
            if change.require_mfa is not None:
                await connection.execute(
                    text("select doctor.set_require_mfa(:enabled)"),
                    {"enabled": change.require_mfa},
                )
            if (
                change.raw_log_download_roles is not None
                or change.report_download_roles is not None
            ):
                await connection.execute(
                    text(
                        "select doctor.set_export_policy(cast(:raw as text[]),"
                        " cast(:report as text[]))"
                    ),
                    {"raw": change.raw_log_download_roles, "report": change.report_download_roles},
                )
            return await self.read(connection)

    @staticmethod
    async def read(connection) -> Policies:  # type: ignore[no-untyped-def]
        row = (
            (
                await connection.execute(
                    text(
                        f"select {COLUMNS} from doctor.tenants"  # noqa: S608
                        " where id = (select doctor.current_tenant_id())"
                    )
                )
            )
            .mappings()
            .one()
        )
        return Policies.model_validate(dict(row))


def get_policy_repository() -> PolicyRepository:
    return PolicyRepository()
