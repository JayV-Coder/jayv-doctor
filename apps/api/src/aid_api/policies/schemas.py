from collections.abc import Sequence
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

RawLogRole = Literal["owner", "admin", "analyst"]
ReportRole = Literal["owner", "admin", "analyst", "viewer"]


def with_owner(roles: Sequence[str] | None) -> None:
    # O Owner nunca sai da lista: a Organização não se tranca fora (o banco confere de novo).
    if roles is not None and "owner" not in roles:
        raise ValueError("a lista precisa do Owner")


class Policies(BaseModel):
    require_mfa: bool
    # Política de exportação (#49): quem baixa o Log bruto e o relatório técnico.
    raw_log_download_roles: list[RawLogRole]
    report_download_roles: list[ReportRole]


class PolicyChange(BaseModel):
    """O que mudar; o que não vier fica como está."""

    # `extra=forbid`: o payload só muda a política, nunca o tenant.
    model_config = ConfigDict(extra="forbid")

    require_mfa: bool | None = None
    raw_log_download_roles: list[RawLogRole] | None = Field(default=None, max_length=3)
    report_download_roles: list[ReportRole] | None = Field(default=None, max_length=4)

    @model_validator(mode="after")
    def check(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("nada a alterar")
        with_owner(self.raw_log_download_roles)
        with_owner(self.report_download_roles)
        return self
