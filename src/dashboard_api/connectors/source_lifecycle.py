"""Tenant scoped lifecycle policy with atomic revision and audit contracts.

Concrete repositories are responsible for enforcing the documented atomic
operations. This module contains policy only and never handles credential
material; references must be authorized against trusted tenant/source state.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from pydantic import ValidationError

from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    CredentialAction,
    CredentialReferenceAuthorizer,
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


class SourceRevisionConflict(SourceLifecycleError):
    """A concurrent or stale write failed its expected-revision check."""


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
    display_name: str | None = None

    def __post_init__(self) -> None:
        if self.display_name is None:
            object.__setattr__(self, "display_name", self.identity.source_id)
        if (
            not isinstance(self.display_name, str)
            or not self.display_name.strip()
            or len(self.display_name) > 160
        ):
            raise ValueError("invalid source display name")
        object.__setattr__(self, "display_name", self.display_name.strip())


@dataclass(frozen=True, slots=True)
class SourceAuditEvent:
    """Allowlisted audit shape; intentionally excludes secret/query material."""

    tenant_id: UUID
    source_id: str
    actor_subject: str
    action: SourceAction
    revision: int


class SourceConfigurationRepository(Protocol):
    """Tenant-qualified CAS persistence port with atomic audit semantics.

    Each method must write the configuration mutation and its sanitized audit
    event in one transaction. `mutate_with_audit` must compare the persisted
    revision with `expected_revision`, apply replacement (or delete it when
    None), and append the supplied audit event atomically. `create_with_audit`
    must be unique by (tenant_id, source_id), allowing the same source ID in
    different tenants. Every lookup/mutation is tenant-qualified.
    """

    async def get(
        self, *, tenant_id: UUID, source_id: str
    ) -> SourceConfiguration | None: ...

    async def create_with_audit(
        self,
        *,
        configuration: SourceConfiguration,
        event: SourceAuditEvent,
    ) -> bool: ...

    async def mutate_with_audit(
        self,
        *,
        tenant_id: UUID,
        source_id: str,
        expected_revision: int,
        replacement: SourceConfiguration | None,
        event: SourceAuditEvent,
    ) -> bool: ...


class SourceLifecycle:
    """Apply CRUD/rotation policy inside a trusted, tenant-authorized scope."""

    def __init__(
        self,
        *,
        repository: SourceConfigurationRepository,
        credential_authorizer: CredentialReferenceAuthorizer,
    ) -> None:
        self._repository = repository
        self._credentials = credential_authorizer

    async def create(
        self,
        *,
        scope: TenantScope,
        identity: SourceIdentity,
        display_name: str | None = None,
    ) -> SourceConfiguration:
        _require_scope(scope)
        if not await self._credential_allowed(
            scope=scope,
            source_id=identity.source_id,
            secret_ref=identity.secret_ref,
            action=CredentialAction.BIND,
        ):
            raise SourceLifecycleError("source credential is not authorized")

        configuration = SourceConfiguration(
            tenant_id=scope.tenant_id, identity=identity, display_name=display_name
        )
        event = _event(scope, configuration, SourceAction.CREATED)
        try:
            created = await self._repository.create_with_audit(
                configuration=configuration, event=event
            )
        except Exception:
            # Suppress the driver/repository exception chain: its message and
            # traceback may contain connection details or credential material.
            raise SourceLifecycleError("source mutation failed") from None
        if not created:
            # Tenant-qualified uniqueness means this cannot reveal another
            # tenant's source identifier.
            raise SourceAlreadyExists("source already exists")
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
            tenant_id=scope.tenant_id,
            identity=identity,
            revision=current.revision + 1,
            display_name=current.display_name,
        )
        await self._commit_mutation(
            scope=scope,
            current=current,
            replacement=updated,
            action=SourceAction.UPDATED,
        )
        return updated

    async def rotate_secret(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        secret_ref: str,
    ) -> SourceConfiguration:
        """Replace an authorized opaque reference; secret contents never enter policy."""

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
        if not await self._credential_allowed(
            scope=scope,
            source_id=source_id,
            secret_ref=secret_ref,
            action=CredentialAction.BIND,
        ):
            raise SourceLifecycleError("source credential is not authorized")
        rotated = SourceConfiguration(
            tenant_id=scope.tenant_id,
            identity=identity,
            revision=current.revision + 1,
            display_name=current.display_name,
        )
        await self._commit_mutation(
            scope=scope,
            current=current,
            replacement=rotated,
            action=SourceAction.SECRET_ROTATED,
        )
        return rotated

    async def delete(self, *, scope: TenantScope, source_id: str) -> None:
        _require_scope(scope)
        current = await self._owned_configuration(scope=scope, source_id=source_id)
        await self._commit_mutation(
            scope=scope,
            current=current,
            replacement=None,
            action=SourceAction.DELETED,
        )

    async def _owned_configuration(
        self, *, scope: TenantScope, source_id: str
    ) -> SourceConfiguration:
        try:
            current = await self._repository.get(tenant_id=scope.tenant_id, source_id=source_id)
        except Exception:
            # Do not let a storage diagnostic escape through a traceback.
            raise SourceLifecycleError("source lookup failed") from None
        if current is None:
            raise SourceNotFound("source not found")
        try:
            authorize_resource_tenant(scope=scope, resource_tenant_id=current.tenant_id)
        except AuthorizationDenied:
            raise SourceNotFound("source not found") from None
        return current

    async def _credential_allowed(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        secret_ref: str,
        action: CredentialAction,
    ) -> bool:
        try:
            result = await self._credentials.is_authorized(
                scope=scope,
                source_id=source_id,
                secret_ref=secret_ref,
                action=action,
            )
        except Exception:
            return False
        return result is True

    async def _commit_mutation(
        self,
        *,
        scope: TenantScope,
        current: SourceConfiguration,
        replacement: SourceConfiguration | None,
        action: SourceAction,
    ) -> None:
        event = _event(scope, current if replacement is None else replacement, action)
        try:
            committed = await self._repository.mutate_with_audit(
                tenant_id=scope.tenant_id,
                source_id=current.identity.source_id,
                expected_revision=current.revision,
                replacement=replacement,
                event=event,
            )
        except Exception:
            # Suppress the driver/repository exception chain: its message and
            # traceback may contain connection details or credential material.
            raise SourceLifecycleError("source mutation failed") from None
        if not committed:
            raise SourceRevisionConflict("source revision changed")


def _event(
    scope: TenantScope, configuration: SourceConfiguration, action: SourceAction
) -> SourceAuditEvent:
    return SourceAuditEvent(
        tenant_id=scope.tenant_id,
        source_id=configuration.identity.source_id,
        actor_subject=scope.subject,
        action=action,
        revision=configuration.revision,
    )


def _require_scope(scope: TenantScope) -> None:
    if not isinstance(scope, TenantScope) or not scope.subject:
        raise AuthorizationDenied("source access denied")
