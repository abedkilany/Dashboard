"""Create the initial tenant and audit metadata schema.

Revision ID: 0001_tenant_audit
Revises:
"""

from alembic import op

revision = "0001_tenant_audit"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create tenant-scoped metadata with row-level access controls."""
    op.execute("CREATE SCHEMA dashboard_metadata AUTHORIZATION dashboard_migrator")
    op.execute("REVOKE ALL ON SCHEMA dashboard_metadata FROM PUBLIC")
    op.execute("GRANT USAGE ON SCHEMA dashboard_metadata TO dashboard_app")

    op.execute(
        """
        CREATE TABLE dashboard_metadata.tenants (
            tenant_id uuid PRIMARY KEY,
            created_at timestamptz NOT NULL DEFAULT now(),
            status text NOT NULL DEFAULT 'active'
                CHECK (status IN ('active', 'suspended'))
        )
        """
    )
    op.execute(
        """
        CREATE TABLE dashboard_metadata.audit_events (
            event_id uuid PRIMARY KEY,
            tenant_id uuid NOT NULL
                REFERENCES dashboard_metadata.tenants (tenant_id),
            actor_ref text NOT NULL CHECK (length(btrim(actor_ref)) > 0),
            action text NOT NULL CHECK (length(btrim(action)) > 0),
            target_ref text NOT NULL CHECK (length(btrim(target_ref)) > 0),
            outcome text NOT NULL CHECK (length(btrim(outcome)) > 0),
            request_id uuid NOT NULL,
            occurred_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_audit_events_tenant_time "
        "ON dashboard_metadata.audit_events (tenant_id, occurred_at DESC)"
    )

    for table in ("tenants", "audit_events"):
        qualified_table = f"dashboard_metadata.{table}"
        op.execute(f"ALTER TABLE {qualified_table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {qualified_table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_scope ON {qualified_table}
            USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
            WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
            """
        )

    op.execute("GRANT SELECT ON dashboard_metadata.tenants TO dashboard_app")
    op.execute(
        "GRANT SELECT, INSERT ON dashboard_metadata.audit_events TO dashboard_app"
    )
    op.execute(
        "ALTER DEFAULT PRIVILEGES FOR ROLE dashboard_migrator "
        "IN SCHEMA dashboard_metadata REVOKE ALL ON TABLES FROM PUBLIC"
    )


def downgrade() -> None:
    """Drop the complete T05-owned schema; data loss is explicit and bounded."""
    op.execute("DROP TABLE dashboard_metadata.audit_events")
    op.execute("DROP TABLE dashboard_metadata.tenants")
    op.execute("DROP SCHEMA dashboard_metadata")
