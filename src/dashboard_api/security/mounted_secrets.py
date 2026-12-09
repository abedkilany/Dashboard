"""Resolve only tenant/source/revision-bound server-mounted credentials."""

from __future__ import annotations

import asyncio
import os
import re
import stat
from pathlib import Path
from uuid import UUID

from dashboard_api.connectors.source_lifecycle import SourceConfigurationRepository
from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    AuthorizedSecretResolver,
    CredentialAction,
    CredentialReferenceAuthorizer,
    TenantScope,
)

_SOURCE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_MAX_SECRET_BYTES = 8192


class PostgresAuthorizedSecretResolver(AuthorizedSecretResolver):
    """Read a narrowly mounted secret only after live ownership/grant checks.

    The path layout is ``<root>/<tenant UUID>/<source ID>/<revision>/<ref>``.
    The path is constructed from validated identifiers, never from an arbitrary
    filesystem path supplied by a request.
    """

    def __init__(
        self,
        *,
        repository: SourceConfigurationRepository,
        credential_authorizer: CredentialReferenceAuthorizer,
        root: str | Path,
    ) -> None:
        self._repository = repository
        self._credential_authorizer = credential_authorizer
        self._root = Path(root)

    async def resolve_for_source(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        source_revision: int,
        secret_ref: str,
    ) -> str:
        if (
            not isinstance(scope, TenantScope)
            or type(scope.tenant_id) is not UUID
            or not isinstance(source_id, str)
            or _SOURCE_ID.fullmatch(source_id) is None
            or type(source_revision) is not int
            or source_revision < 1
        ):
            raise AuthorizationDenied("source credential unavailable")
        try:
            configuration = await self._repository.get(
                tenant_id=scope.tenant_id, source_id=source_id
            )
            if (
                configuration is None
                or configuration.revision != source_revision
                or configuration.identity.secret_ref != secret_ref
                or not await self._credential_authorizer.is_authorized(
                    scope=scope,
                    source_id=source_id,
                    secret_ref=secret_ref,
                    action=CredentialAction.RESOLVE,
                )
            ):
                raise AuthorizationDenied("source credential unavailable")
            return await asyncio.to_thread(
                self._read_mounted,
                scope.tenant_id,
                source_id,
                source_revision,
                secret_ref,
            )
        except AuthorizationDenied:
            raise
        except Exception:
            # Filesystem and database errors are deliberately redacted.
            raise AuthorizationDenied("source credential unavailable") from None

    def _read_mounted(
        self,
        tenant_id: UUID,
        source_id: str,
        source_revision: int,
        secret_ref: str,
    ) -> str:
        prefix, separator, relative_ref = secret_ref.partition("://")
        if prefix != "secret" or not separator:
            raise AuthorizationDenied("source credential unavailable")
        segments = relative_ref.split("/")
        if any(not segment or segment in {".", ".."} for segment in segments):
            raise AuthorizationDenied("source credential unavailable")
        if any(re.fullmatch(r"[A-Za-z0-9._-]+", segment) is None for segment in segments):
            raise AuthorizationDenied("source credential unavailable")

        root = self._root.resolve(strict=True)
        directory_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        file_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        root_descriptor = os.open(root, directory_flags)
        directory_descriptors = [root_descriptor]
        descriptor = -1
        try:
            # Walk one component at a time relative to already opened directory
            # descriptors. O_NOFOLLOW rejects symlink swaps at every level and
            # the only root-relative components are server-derived identifiers
            # plus the validated opaque secret reference.
            components = [str(tenant_id), source_id, str(source_revision), *segments]
            for component in components[:-1]:
                directory_descriptors.append(os.open(
                    component, directory_flags, dir_fd=directory_descriptors[-1]
                ))
            descriptor = os.open(
                components[-1], file_flags, dir_fd=directory_descriptors[-1]
            )
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) & 0o077:
                raise AuthorizationDenied("source credential unavailable")
            if info.st_size < 1 or info.st_size > _MAX_SECRET_BYTES:
                raise AuthorizationDenied("source credential unavailable")
            chunks: list[bytes] = []
            remaining = _MAX_SECRET_BYTES + 1
            while remaining:
                piece = os.read(descriptor, min(remaining, 1024))
                if not piece:
                    break
                chunks.append(piece)
                remaining -= len(piece)
            payload = b"".join(chunks)
            if len(payload) != info.st_size or len(payload) > _MAX_SECRET_BYTES:
                raise AuthorizationDenied("source credential unavailable")
            value = payload.decode("utf-8").rstrip("\r\n")
            if not value:
                raise AuthorizationDenied("source credential unavailable")
            return value
        finally:
            if descriptor >= 0:
                os.close(descriptor)
            for directory_descriptor in reversed(directory_descriptors):
                os.close(directory_descriptor)
