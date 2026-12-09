"""Short-lived opaque bearer sessions backed by tenant-bound digests."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol
from uuid import UUID

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from dashboard_api.security.tenant_authorization import VerifiedPrincipal

DEFAULT_SESSION_LIFETIME = timedelta(minutes=60)
MINIMUM_TOKEN_BYTES = 32


@dataclass(frozen=True, slots=True)
class AuthenticatedSession:
    """Server-verified session metadata; the bearer token is never retained."""

    principal: VerifiedPrincipal
    tenant_id: UUID
    session_id: UUID
    token_digest: str
    expires_at: datetime


class OpaqueSessionStore(Protocol):
    async def lookup_digest(self, token_digest: str) -> AuthenticatedSession | None: ...

    async def revoke(self, session: AuthenticatedSession, *, request_id: UUID) -> bool: ...


def digest_session_token(token: str) -> str:
    """Return a stable one-way digest for a high-entropy bearer token."""
    return hashlib.sha256(token.encode("ascii", errors="strict")).hexdigest()


def mint_session_token(*, entropy_bytes: int = MINIMUM_TOKEN_BYTES) -> str:
    """Mint an unguessable URL-safe token; fewer than 256 bits are forbidden."""
    if type(entropy_bytes) is not int or entropy_bytes < MINIMUM_TOKEN_BYTES:
        raise ValueError("session entropy must be at least 32 bytes")
    return secrets.token_urlsafe(entropy_bytes)


class PostgresOpaqueSessionStore:
    """Resolve/revoke a token only inside an isolated transaction scope."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def lookup_digest(self, token_digest: str) -> AuthenticatedSession | None:
        if not isinstance(token_digest, str) or len(token_digest) != 64:
            return None
        async with self._engine.begin() as connection:
            await connection.execute(text("SET LOCAL ROLE dashboard_app"))
            await connection.execute(
                text("SELECT set_config('app.session_token_digest', :digest, true)"),
                {"digest": token_digest},
            )
            result = await connection.execute(
                text(
                    "SELECT session_id, tenant_id, subject_ref, token_digest, expires_at, revoked_at "
                    "FROM dashboard_metadata.auth_sessions WHERE token_digest = :digest"
                ),
                {"digest": token_digest},
            )
            row = result.mappings().one_or_none()
        if row is None or row["revoked_at"] is not None:
            return None
        expires_at = row["expires_at"]
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= datetime.now(timezone.utc):
            return None
        # PostgreSQL locates the candidate row by digest. Compare the returned
        # value in constant time before accepting it as a valid session.
        if not hmac.compare_digest(str(row["token_digest"]), token_digest):
            return None
        tenant_id = row["tenant_id"]
        if not isinstance(tenant_id, UUID):
            return None
        return AuthenticatedSession(
            principal=VerifiedPrincipal(
                subject=str(row["subject_ref"]), verified=True, tenant_id=tenant_id
            ),
            tenant_id=tenant_id,
            session_id=row["session_id"],
            token_digest=str(row["token_digest"]),
            expires_at=expires_at,
        )

    async def revoke(self, session: AuthenticatedSession, *, request_id: UUID) -> bool:
        """Revoke only this request's current token and record a safe audit row."""
        async with self._engine.begin() as connection:
            await connection.execute(text("SET LOCAL ROLE dashboard_app"))
            await connection.execute(
                text("SELECT set_config('app.tenant_id', :tenant, true)"),
                {"tenant": str(session.tenant_id)},
            )
            await connection.execute(
                text("SELECT set_config('app.subject_ref', :subject, true)"),
                {"subject": session.principal.subject},
            )
            await connection.execute(
                text("SELECT set_config('app.session_token_digest', :digest, true)"),
                {"digest": session.token_digest},
            )
            changed = await connection.execute(
                text(
                    "UPDATE dashboard_metadata.auth_sessions SET revoked_at = now() "
                    "WHERE session_id = :session_id AND tenant_id = :tenant_id "
                    "AND subject_ref = :subject_ref AND token_digest = :digest "
                    "AND revoked_at IS NULL"
                ),
                {
                    "session_id": str(session.session_id),
                    "tenant_id": str(session.tenant_id),
                    "subject_ref": session.principal.subject,
                    "digest": session.token_digest,
                },
            )
            if changed.rowcount != 1:
                return False
            await connection.execute(
                text(
                    "INSERT INTO dashboard_metadata.audit_events "
                    "(event_id, tenant_id, actor_ref, action, target_ref, outcome, request_id) "
                    "VALUES (:event_id, :tenant_id, :actor, 'session.revoked', :target, 'success', :request_id)"
                ),
                {
                    "event_id": str(UUID(int=secrets.randbits(128))),
                    "tenant_id": str(session.tenant_id),
                    "actor": session.principal.subject,
                    "target": str(session.session_id),
                    "request_id": str(request_id),
                },
            )
            return True


class OpaqueBearerAuthenticator:
    """Authenticate only server-issued bearer tokens stored as digests."""

    def __init__(self, store: OpaqueSessionStore) -> None:
        self.store = store

    async def authenticate_token(self, token: str) -> AuthenticatedSession | None:
        if not isinstance(token, str) or not token or len(token) > 256:
            return None
        try:
            digest = digest_session_token(token)
        except (UnicodeEncodeError, ValueError):
            return None
        return await self.store.lookup_digest(digest)

    async def authenticate(self, request: Request) -> AuthenticatedSession | None:
        authorization = request.headers.get("authorization", "")
        scheme, separator, token = authorization.partition(" ")
        if not separator or scheme.lower() != "bearer" or not token:
            return None
        return await self.authenticate_token(token)
