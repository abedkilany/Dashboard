"""Add tenant-scoped dashboard heads and immutable layout revisions.

Revision ID: 0002_dashboard_layouts
Revises: 0001_tenant_audit
"""

from alembic import op

revision = "0002_dashboard_layouts"
down_revision = "0001_tenant_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create RLS-protected current pointers and append-only layout revisions."""
    op.execute(
        """
        CREATE TABLE dashboard_metadata.dashboard_heads (
            tenant_id uuid NOT NULL
                REFERENCES dashboard_metadata.tenants (tenant_id),
            dashboard_id text NOT NULL
                CHECK (dashboard_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'),
            current_revision integer NOT NULL CHECK (current_revision >= 1),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_dashboard_heads PRIMARY KEY (tenant_id, dashboard_id)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE dashboard_metadata.dashboard_layout_revisions (
            tenant_id uuid NOT NULL,
            dashboard_id text NOT NULL,
            revision integer NOT NULL CHECK (revision >= 1),
            schema_version smallint NOT NULL CHECK (schema_version = 1),
            layout jsonb NOT NULL
                CHECK (jsonb_typeof(layout) = 'object')
                CHECK (
                    jsonb_typeof(layout->'schema_version') = 'number'
                    AND layout->>'schema_version' = '1'
                )
                CHECK (
                    jsonb_typeof(layout->'dashboard_id') = 'string'
                    AND layout->>'dashboard_id' = dashboard_id
                ),
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, dashboard_id, revision),
            FOREIGN KEY (tenant_id, dashboard_id)
                REFERENCES dashboard_metadata.dashboard_heads (tenant_id, dashboard_id)
                ON DELETE CASCADE
        )
        """
    )

    for table in ("dashboard_heads", "dashboard_layout_revisions"):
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

    op.execute(
        "GRANT SELECT, INSERT, UPDATE (current_revision, updated_at) "
        "ON dashboard_metadata.dashboard_heads TO dashboard_app"
    )
    op.execute(
        "GRANT SELECT, INSERT ON dashboard_metadata.dashboard_layout_revisions "
        "TO dashboard_app"
    )
    op.execute(
        "ALTER DEFAULT PRIVILEGES FOR ROLE dashboard_migrator "
        "IN SCHEMA dashboard_metadata REVOKE ALL ON TABLES FROM PUBLIC"
    )


def downgrade() -> None:
    """Drop only dashboard tables introduced by this revision."""
    op.execute("DROP TABLE dashboard_metadata.dashboard_layout_revisions")
    op.execute("DROP TABLE dashboard_metadata.dashboard_heads")
