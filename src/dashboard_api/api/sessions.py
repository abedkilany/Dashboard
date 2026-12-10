"""Opaque bearer session validation and caller-scoped revocation routes."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field

from dashboard_api.security.session_tokens import (
    AuthenticatedSession,
    OpaqueBearerAuthenticator,
)

router = APIRouter(prefix="/api/v1/sessions", tags=["sessions"])
_security_log = logging.getLogger("dashboard.security")


class SessionSignInRequest(BaseModel):
    """A provisioned short-lived token entered by the pilot user."""

    model_config = ConfigDict(extra="forbid", strict=True)
    token: Annotated[str, Field(min_length=40, max_length=256)]


class SessionResponse(BaseModel):
    """Non-secret metadata for a successfully checked bearer token."""

    expires_at: datetime


async def session_authenticator(request: Request) -> OpaqueBearerAuthenticator:
    authenticator = getattr(request.app.state, "session_authenticator", None)
    if not isinstance(authenticator, OpaqueBearerAuthenticator):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
    return authenticator


@router.post("", response_model=SessionResponse)
async def sign_in(payload: SessionSignInRequest, request: Request) -> SessionResponse:
    """Check a pre-provisioned token without issuing or returning credentials."""
    authenticator = await session_authenticator(request)
    try:
        session = await authenticator.authenticate_token(payload.token)
    except Exception:
        # Token values and backend diagnostics are intentionally omitted.
        session = None
    if session is None:
        _security_log.warning(
            "authentication.denied",
            extra={"request_id": getattr(request.state, "request_id", None)},
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED) from None
    return SessionResponse(expires_at=session.expires_at)


@router.delete("/current", status_code=status.HTTP_204_NO_CONTENT, response_class=Response, response_model=None)
async def sign_out(request: Request) -> Response:
    """Revoke the caller's current bearer token and write a safe audit record."""
    session = getattr(request.state, "authenticated_session", None)
    store = getattr(request.app.state, "session_store", None)
    if not isinstance(session, AuthenticatedSession) or not callable(
        getattr(store, "revoke", None)
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    raw_request_id = getattr(request.state, "request_id", None)
    try:
        request_id = UUID(str(raw_request_id))
        revoked = await store.revoke(session, request_id=request_id)
    except Exception:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None
    if not revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
