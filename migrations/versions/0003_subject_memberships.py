"""Add durable tenant membership for trusted server identities.

Revision ID: 0003_subject_memberships
Revises: 0002_dashboard_layouts
"""

from alembic import op

revision = "0003_subject_memberships"
down_revision = "0002_dashboard_layouts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Store current membership references; identity proof stays external."""
    op.execute(
        """
        CREATE TABLE dashboard_metadata.tenant_memberships (
            tenant_id uuid NOT NULL
                REFERENCES dashboard_metadata.tenants (tenant_id),
            subject_ref text NOT NULL CHECK (length(btrim(subject_ref)) > 0),
            active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, subject_ref)
        )
        """
    )
    op.execute("ALTER TABLE dashboard_metadata.tenant_memberships ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE dashboard_metadata.tenant_memberships FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY trusted_subject_scope ON dashboard_metadata.tenant_memberships
        USING (
            tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid
            AND subject_ref = NULLIF(current_setting('app.subject_ref', true), '')
        )
        WITH CHECK (
            tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid
            AND subject_ref = NULLIF(current_setting('app.subject_ref', true), '')
        )
        """
    )
    # Runtime may read only a row selected by both trusted request context
    # variables; membership provisioning remains an administrative operation.
    op.execute("GRANT SELECT ON dashboard_metadata.tenant_memberships TO dashboard_app")
    op.execute(
        "ALTER DEFAULT PRIVILEGES FOR ROLE dashboard_migrator "
        "IN SCHEMA dashboard_metadata REVOKE ALL ON TABLES FROM PUBLIC"
    )


def downgrade() -> None:
    """Drop only the membership table introduced by this revision."""
    op.execute("DROP TABLE dashboard_metadata.tenant_memberships")
