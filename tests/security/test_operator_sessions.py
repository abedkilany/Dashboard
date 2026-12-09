"""Operator-only token provisioning tests; no database process is started."""

import hashlib
import re

import pytest

from dashboard_api.security.operator_sessions import _issue


class _Result:
    def __init__(self, row):
        self._row = row

    def fetchone(self):
        return self._row


class _SyntheticConnection:
    def __init__(self):
        self.statements = []

    def execute(self, statement, parameters=()):
        self.statements.append((str(statement), parameters))
        if "SELECT active FROM dashboard_metadata.tenant_memberships" in str(statement):
            return _Result((True,))
        if "SELECT status FROM dashboard_metadata.tenants" in str(statement):
            return _Result(("active",))
        return _Result(None)


def test_operator_issue_stores_only_digest_and_audits_nonsecret_session_id():
    from argparse import Namespace
    from uuid import uuid4

    connection = _SyntheticConnection()
    args = Namespace(
        expires_minutes=60,
        subject_ref="synthetic-user",
        operator_ref="synthetic-operator",
        tenant_id=uuid4(),
    )

    token = _issue(connection, args)

    assert re.fullmatch(r"[A-Za-z0-9_-]{40,}", token)
    session_insert = next(
        params for sql, params in connection.statements
        if "INSERT INTO dashboard_metadata.auth_sessions" in sql
    )
    assert session_insert[3] == hashlib.sha256(token.encode("ascii")).hexdigest()
    assert token not in repr(session_insert)
    audit = next(
        params for sql, params in connection.statements
        if "INSERT INTO dashboard_metadata.audit_events" in sql
    )
    assert audit[3] == "session.issued"
    assert audit[4] != token


def test_operator_issue_rejects_lifetime_over_one_hour():
    from argparse import Namespace
    from uuid import uuid4

    with pytest.raises(ValueError):
        _issue(_SyntheticConnection(), Namespace(
            expires_minutes=61,
            subject_ref="synthetic-user",
            operator_ref="synthetic-operator",
            tenant_id=uuid4(),
        ))
