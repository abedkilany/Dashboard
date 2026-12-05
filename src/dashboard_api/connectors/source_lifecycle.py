"""Tenant scoped lifecycle policy for read-only source configurations.

This module owns policy only. Concrete persistence, audit delivery, secret
storage, HTTP wiring, and connector execution are supplied by other layers.
Credential material is never accepted here: the connector contract admits an
opaque secret-store reference only.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from pydantic import ValidationError

from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    TenantScope,
    authorize_resource_tenant,
)

from .contract import SourceIdentity


class SourceLifecycleError(Exception):
    """Safe lifecycle failure without configuration or secret details."""


class SourceNotFound(SourceLifecycleError):
    """The source does not exist within the caller's tenant scope."""


class SourceAlreadyExists(SourceLifecycleError):
    """A source with this identifier already exists in the tenant."""


class SourceAction(StrEnum):
    CREATED = "created"
    UPDATED = "updated"
    SECRET_ROTATED = "secret_rotated"
    DELETED = "deleted"


@dataclass(frozen=True, slots=True)
class SourceConfiguration:
    """Tenant-owned connector identity and monotonic configuration revision."""

    tenant_id: UUID
    identity: SourceIdentity
    revision: int = 1


@dataclass(frozen=True, slots=True)
class SourceAuditEvent:
    """Allowlisted audit shape; intentionally excludes secret/query material."""

    tenant_id: UUID
    source_id: str
    actor_subject: str
    action: SourceAction
    revision: int


class SourceConfigurationRepository(Protocol):
    """Persistence port; implementations must preserve tenant ownership."""

    async def get(self, *, source_id: str) -> SourceConfiguration | None: ...

    async def create(self, configuration: SourceConfiguration) -> None: ...

    async def save(self, configuration: SourceConfiguration) -> None: ...

    async def delete(self, *, source_id: str) -> None: ...


class SourceAuditSink(Protocol):
    """Append a sanitized lifecycle audit event."""

    async def append(self, event: SourceAuditEvent) -> None: ...


class SourceLifecycle:
    """Apply CRUD/rotation policy within an already authorized tenant scope."""

    def __init__(
        self,
        *,
        repository: SourceConfigurationRepository,
        audit: SourceAuditSink,
    ) -> None:
        self._repository = repository
        self._audit = audit

    async def create(self, *, scope: TenantScope, identity: SourceIdentity) -> SourceConfiguration:
        _require_scope(scope)
        existing = await self._repository.get(source_id=identity.source_id)
        if existing is not None:
            try:
                authorize_resource_tenant(scope=scope, resource_tenant_id=existing.tenant_id)
            except AuthorizationDenied:
                raise SourceNotFound("source not found") from None
            raise SourceAlreadyExists("source already exists")

        configuration = SourceConfiguration(tenant_id=scope.tenant_id, identity=identity)
        await self._repository.create(configuration)
        await self._audit_change(scope, configuration, SourceAction.CREATED)
        return configuration

    async def update(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        identity: SourceIdentity,
    ) -> SourceConfiguration:
        """Update non-secret metadata without implicitly rotating credentials."""

        _require_scope(scope)
        current = await self._owned_configuration(scope=scope, source_id=source_id)
        if identity.source_id != source_id or identity.secret_ref != current.identity.secret_ref:
            raise SourceLifecycleError("invalid source update")
        updated = SourceConfiguration(
            tenant_id=current.tenant_id,
            identity=identity,
            revision=current.revision + 1,
        )
        await self._repository.save(updated)
        await self._audit_change(scope, updated, SourceAction.UPDATED)
        return updated

    async def rotate_secret(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        secret_ref: str,
    ) -> SourceConfiguration:
        """Replace only the opaque reference; secret contents never enter policy."""

        _require_scope(scope)
        current = await self._owned_configuration(scope=scope, source_id=source_id)
        try:
            identity = SourceIdentity(
                source_id=source_id,
                engine=current.identity.engine,
                secret_ref=secret_ref,
                read_only=True,
            )
        except (ValidationError, ValueError):
            raise SourceLifecycleError("invalid source credential reference") from None
        rotated = SourceConfiguration(
            tenant_id=current.tenant_id,
            identity=identity,
            revision=current.revision + 1,
        )
        await self._repository.save(rotated)
        await self._audit_change(scope, rotated, SourceAction.SECRET_ROTATED)
        return rotated

    async def delete(self, *, scope: TenantScope, source_id: str) -> None:
        _require_scope(scope)
        current = await self._owned_configuration(scope=scope, source_id=source_id)
        await self._repository.delete(source_id=source_id)
        await self._audit_change(scope, current, SourceAction.DELETED)

    async def _owned_configuration(
        self,
        *,
        scope: TenantScope,
        source_id: str,
    ) -> SourceConfiguration:
        current = await self._repository.get(source_id=source_id)
        if current is None:
            raise SourceNotFound("source not found")
        try:
            authorize_resource_tenant(scope=scope, resource_tenant_id=current.tenant_id)
        except AuthorizationDenied:
            # Do not reveal whether another tenant owns this identifier.
            raise SourceNotFound("source not found") from None
        return current

    async def _audit_change(
        self,
        scope: TenantScope,
        configuration: SourceConfiguration,
        action: SourceAction,
    ) -> None:
        await self._audit.append(
            SourceAuditEvent(
                tenant_id=scope.tenant_id,
                source_id=configuration.identity.source_id,
                actor_subject=scope.subject,
                action=action,
                revision=configuration.revision,
            )
        )


def _require_scope(scope: TenantScope) -> None:
    if not isinstance(scope, TenantScope) or not scope.subject:
        raise AuthorizationDenied("source access denied")
