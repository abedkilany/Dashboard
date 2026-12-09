"""Operator-only synthetic pilot user, grant, and session provisioning CLI.

The database URL must belong to a separately provisioned login that can SET
ROLE dashboard_bootstrap. Tokens are printed exactly once after commit; only
their SHA-256 digests are stored in PostgreSQL.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import psycopg

from dashboard_api.security.session_tokens import digest_session_token, mint_session_token


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dashboard-operator-sessions")
    sub = parser.add_subparsers(dest="command", required=True)

    provision = sub.add_parser("provision", help="create a synthetic tenant membership")
    provision.add_argument("--tenant-id", required=True, type=UUID)
    provision.add_argument("--subject-ref", required=True)
    provision.add_argument("--operator-ref", required=True)

    grant = sub.add_parser("grant-source", help="assign source actions to a tenant role")
    grant.add_argument("--tenant-id", required=True, type=UUID)
    grant.add_argument("--subject-ref", required=True)
    grant.add_argument("--role-ref", required=True)
    grant.add_argument("--source-id", required=True)
    grant.add_argument("--actions", required=True)
    grant.add_argument("--operator-ref", required=True)

    resource = sub.add_parser("grant-resource", help="grant semantic/dashboard actions")
    resource.add_argument("--tenant-id", required=True, type=UUID)
    resource.add_argument("--subject-ref", required=True)
    resource.add_argument("--role-ref", required=True)
    resource.add_argument("--resource-type", required=True, choices=("semantic_model", "kpi", "dashboard"))
    resource.add_argument("--resource-id", required=True)
    resource.add_argument("--actions", required=True)
    resource.add_argument("--operator-ref", required=True)

    dataset = sub.add_parser("grant-dataset", help="grant analytical dataset actions")
    dataset.add_argument("--tenant-id", required=True, type=UUID)
    dataset.add_argument("--subject-ref", required=True)
    dataset.add_argument("--role-ref", required=True)
    dataset.add_argument("--source-id", required=True)
    dataset.add_argument("--dataset-id", required=True)
    dataset.add_argument("--actions", required=True)
    dataset.add_argument("--operator-ref", required=True)

    issue = sub.add_parser("issue", help="issue a short-lived opaque bearer token")
    issue.add_argument("--tenant-id", required=True, type=UUID)
    issue.add_argument("--subject-ref", required=True)
    issue.add_argument("--operator-ref", required=True)
    issue.add_argument("--expires-minutes", type=int, default=60)

    revoke = sub.add_parser("revoke", help="revoke a session using its non-secret ID")
    revoke.add_argument("--session-id", required=True, type=UUID)
    revoke.add_argument("--operator-ref", required=True)
    return parser


def _safe_ref(value: str, *, max_length: int = 256) -> str:
    if not value or not value.strip() or len(value) > max_length or "\x00" in value:
        raise ValueError("invalid operator reference")
    return value.strip()


def _context(connection, tenant_id: UUID, subject_ref: str) -> None:
    connection.execute("SELECT set_config('app.tenant_id', %s, true)", (str(tenant_id),))
    connection.execute("SELECT set_config('app.subject_ref', %s, true)", (subject_ref,))


def _audit(connection, tenant_id: UUID, operator_ref: str, action: str, target_ref: str) -> None:
    connection.execute(
        "INSERT INTO dashboard_metadata.audit_events "
        "(event_id, tenant_id, actor_ref, action, target_ref, outcome, request_id) "
        "VALUES (%s, %s, %s, %s, %s, 'success', %s)",
        (str(uuid4()), str(tenant_id), operator_ref, action, target_ref, str(uuid4())),
    )


def _provision(connection, args) -> None:
    subject = _safe_ref(args.subject_ref)
    operator = _safe_ref(args.operator_ref)
    _context(connection, args.tenant_id, subject)
    connection.execute(
        "INSERT INTO dashboard_metadata.tenants (tenant_id) VALUES (%s) "
        "ON CONFLICT (tenant_id) DO NOTHING",
        (str(args.tenant_id),),
    )
    connection.execute(
        "INSERT INTO dashboard_metadata.tenant_memberships "
        "(tenant_id, subject_ref, active) VALUES (%s, %s, true) "
        "ON CONFLICT (tenant_id, subject_ref) DO UPDATE "
        "SET active = true, updated_at = now()",
        (str(args.tenant_id), subject),
    )
    _audit(connection, args.tenant_id, operator, "membership.provisioned", subject)


def _grant_source(connection, args) -> None:
    subject = _safe_ref(args.subject_ref)
    operator = _safe_ref(args.operator_ref)
    role = _safe_ref(args.role_ref, max_length=96)
    source = _safe_ref(args.source_id, max_length=128)
    actions = set(args.actions.split(","))
    if not actions or not actions <= {"bind", "resolve", "mapping.approve", "mapping.reject"}:
        raise ValueError("invalid source action")
    _context(connection, args.tenant_id, subject)
    connection.execute(
        "INSERT INTO dashboard_metadata.tenant_roles (tenant_id, role_ref) VALUES (%s, %s) "
        "ON CONFLICT DO NOTHING",
        (str(args.tenant_id), role),
    )
    connection.execute(
        "INSERT INTO dashboard_metadata.subject_role_memberships "
        "(tenant_id, subject_ref, role_ref, active) VALUES (%s, %s, %s, true) "
        "ON CONFLICT (tenant_id, subject_ref, role_ref) DO UPDATE "
        "SET active = true, updated_at = now()",
        (str(args.tenant_id), subject, role),
    )
    for action in sorted(actions):
        connection.execute(
            "INSERT INTO dashboard_metadata.source_role_grants "
            "(tenant_id, role_ref, source_id, action, granted) VALUES (%s, %s, %s, %s, true) "
            "ON CONFLICT (tenant_id, role_ref, source_id, action) DO UPDATE "
            "SET granted = true, updated_at = now()",
            (str(args.tenant_id), role, source, action),
        )
    _audit(connection, args.tenant_id, operator, "source.grant.provisioned", f"{role}:{source}")


def _role_membership(connection, *, tenant_id: UUID, subject: str, role: str) -> None:
    connection.execute(
        "INSERT INTO dashboard_metadata.tenant_roles (tenant_id, role_ref) VALUES (%s, %s) "
        "ON CONFLICT DO NOTHING",
        (str(tenant_id), role),
    )
    connection.execute(
        "INSERT INTO dashboard_metadata.subject_role_memberships "
        "(tenant_id, subject_ref, role_ref, active) VALUES (%s, %s, %s, true) "
        "ON CONFLICT (tenant_id, subject_ref, role_ref) DO UPDATE "
        "SET active = true, updated_at = now()",
        (str(tenant_id), subject, role),
    )


def _grant_resource(connection, args) -> None:
    subject = _safe_ref(args.subject_ref)
    operator = _safe_ref(args.operator_ref)
    role = _safe_ref(args.role_ref, max_length=96)
    resource_id = _safe_ref(args.resource_id, max_length=128)
    actions = set(args.actions.split(","))
    if not actions or not actions <= {"read", "define", "execute"}:
        raise ValueError("invalid resource action")
    _context(connection, args.tenant_id, subject)
    _role_membership(connection, tenant_id=args.tenant_id, subject=subject, role=role)
    for action in sorted(actions):
        connection.execute(
            "INSERT INTO dashboard_metadata.resource_role_grants "
            "(tenant_id, role_ref, resource_type, resource_id, action, granted) "
            "VALUES (%s, %s, %s, %s, %s, true) "
            "ON CONFLICT (tenant_id, role_ref, resource_type, resource_id, action) "
            "DO UPDATE SET granted = true, revision = dashboard_metadata.resource_role_grants.revision + 1, updated_at = now()",
            (str(args.tenant_id), role, args.resource_type, resource_id, action),
        )
    _audit(connection, args.tenant_id, operator, "resource.grant.provisioned", f"{role}:{args.resource_type}:{resource_id}")


def _grant_dataset(connection, args) -> None:
    subject = _safe_ref(args.subject_ref)
    operator = _safe_ref(args.operator_ref)
    role = _safe_ref(args.role_ref, max_length=96)
    source = _safe_ref(args.source_id, max_length=128)
    dataset = _safe_ref(args.dataset_id, max_length=128)
    actions = set(args.actions.split(","))
    if not actions or not actions <= {"read", "query", "write_analytical"}:
        raise ValueError("invalid dataset action")
    _context(connection, args.tenant_id, subject)
    _role_membership(connection, tenant_id=args.tenant_id, subject=subject, role=role)
    for action in sorted(actions):
        connection.execute(
            "INSERT INTO dashboard_metadata.dataset_role_grants "
            "(tenant_id, role_ref, source_id, dataset_id, action, grant_id, granted) "
            "VALUES (%s, %s, %s, %s, %s, %s, true) "
            "ON CONFLICT (tenant_id, role_ref, source_id, dataset_id, action) "
            "DO UPDATE SET granted = true, revision = dashboard_metadata.dataset_role_grants.revision + 1, updated_at = now()",
            (str(args.tenant_id), role, source, dataset, action, str(uuid4())),
        )
    _audit(connection, args.tenant_id, operator, "dataset.grant.provisioned", f"{role}:{source}:{dataset}")


def _issue(connection, args) -> str:
    if type(args.expires_minutes) is not int or not 1 <= args.expires_minutes <= 60:
        raise ValueError("session expiry must be between 1 and 60 minutes")
    subject = _safe_ref(args.subject_ref)
    operator = _safe_ref(args.operator_ref)
    _context(connection, args.tenant_id, subject)
    member = connection.execute(
        "SELECT active FROM dashboard_metadata.tenant_memberships "
        "WHERE tenant_id = %s AND subject_ref = %s",
        (str(args.tenant_id), subject),
    ).fetchone()
    tenant = connection.execute(
        "SELECT status FROM dashboard_metadata.tenants WHERE tenant_id = %s",
        (str(args.tenant_id),),
    ).fetchone()
    if member != (True,) or tenant != ("active",):
        raise ValueError("subject must have active membership in an active tenant")

    token = mint_session_token()
    session_id = uuid4()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=args.expires_minutes)
    connection.execute(
        "INSERT INTO dashboard_metadata.auth_sessions "
        "(session_id, tenant_id, subject_ref, token_digest, issued_by_ref, expires_at) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (
            str(session_id),
            str(args.tenant_id),
            subject,
            digest_session_token(token),
            operator,
            expires_at,
        ),
    )
    _audit(connection, args.tenant_id, operator, "session.issued", str(session_id))
    return token


def _revoke(connection, args) -> None:
    operator = _safe_ref(args.operator_ref)
    row = connection.execute(
        "SELECT tenant_id, subject_ref FROM dashboard_metadata.auth_sessions "
        "WHERE session_id = %s AND revoked_at IS NULL",
        (str(args.session_id),),
    ).fetchone()
    if row is None:
        raise ValueError("active session not found")
    tenant_id, subject = UUID(str(row[0])), str(row[1])
    _context(connection, tenant_id, subject)
    changed = connection.execute(
        "UPDATE dashboard_metadata.auth_sessions SET revoked_at = now() "
        "WHERE session_id = %s AND tenant_id = %s AND revoked_at IS NULL",
        (str(args.session_id), str(tenant_id)),
    )
    if changed.rowcount != 1:
        raise ValueError("active session not found")
    _audit(connection, tenant_id, operator, "session.revoked", str(args.session_id))


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    database_url = os.environ.get("APP_BOOTSTRAP_DATABASE_URL")
    if not database_url:
        print("APP_BOOTSTRAP_DATABASE_URL is required", file=sys.stderr)
        return 2
    token: str | None = None
    try:
        with psycopg.connect(database_url) as connection:
            with connection.transaction():
                connection.execute("SET LOCAL ROLE dashboard_bootstrap")
                if args.command == "provision":
                    _provision(connection, args)
                elif args.command == "grant-source":
                    _grant_source(connection, args)
                elif args.command == "grant-resource":
                    _grant_resource(connection, args)
                elif args.command == "grant-dataset":
                    _grant_dataset(connection, args)
                elif args.command == "issue":
                    token = _issue(connection, args)
                elif args.command == "revoke":
                    _revoke(connection, args)
        if token is not None:
            # Deliberately write the one-time bearer to stdout only.
            print(token)
        return 0
    except Exception:
        # Driver diagnostics may contain connection material or query values.
        print("operator operation failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
