"""Create tenant-qualified analytical rows, checkpoints and idempotency receipts.

Revision ID: analytics_0001
Revises:
"""

from alembic import op

revision = "analytics_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA dashboard_analytics AUTHORIZATION dashboard_analytics_migrator")
    op.execute("REVOKE ALL ON SCHEMA dashboard_analytics FROM PUBLIC")
    op.execute("GRANT USAGE ON SCHEMA dashboard_analytics TO dashboard_analytics_app")
    op.execute(
        """
        CREATE TABLE dashboard_analytics.rows (
            tenant_id uuid NOT NULL,
            dataset_id text NOT NULL,
            source_id text NOT NULL,
            source_revision integer NOT NULL CHECK (source_revision >= 1),
            dataset_revision integer NOT NULL CHECK (dataset_revision >= 0),
            row_id text NOT NULL,
            fields jsonb NOT NULL
                CHECK (jsonb_typeof(fields) = 'array')
                CHECK (octet_length(fields::text) <= 1048576),
            updated_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, dataset_id, source_revision, dataset_revision, row_id)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE dashboard_analytics.sync_checkpoints (
            tenant_id uuid NOT NULL,
            dataset_id text NOT NULL,
            source_id text NOT NULL,
            source_revision integer NOT NULL CHECK (source_revision >= 1),
            dataset_revision integer NOT NULL CHECK (dataset_revision >= 0),
            last_sequence bigint NOT NULL CHECK (last_sequence >= 0),
            checkpoint jsonb NOT NULL CHECK (jsonb_typeof(checkpoint) = 'object'),
            updated_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, dataset_id, source_revision, dataset_revision)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE dashboard_analytics.sync_receipts (
            tenant_id uuid NOT NULL,
            idempotency_key text NOT NULL CHECK (idempotency_key ~ '^[a-f0-9]{64}$'),
            request_fingerprint text NOT NULL CHECK (request_fingerprint ~ '^[a-f0-9]{64}$'),
            receipt jsonb NOT NULL CHECK (jsonb_typeof(receipt) = 'object'),
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, idempotency_key)
        )
        """
    )
    for table in ("rows", "sync_checkpoints", "sync_receipts"):
        op.execute(f"ALTER TABLE dashboard_analytics.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE dashboard_analytics.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_scope ON dashboard_analytics.{table}
            USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
            WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
            """
        )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON dashboard_analytics.rows TO dashboard_analytics_app"
    )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE ON dashboard_analytics.sync_checkpoints TO dashboard_analytics_app"
    )
    op.execute(
        "GRANT SELECT, INSERT ON dashboard_analytics.sync_receipts TO dashboard_analytics_app"
    )
    op.execute(
        "ALTER DEFAULT PRIVILEGES FOR ROLE dashboard_analytics_migrator "
        "IN SCHEMA dashboard_analytics REVOKE ALL ON TABLES FROM PUBLIC"
    )


def downgrade() -> None:
    op.execute("DROP TABLE dashboard_analytics.sync_receipts")
    op.execute("DROP TABLE dashboard_analytics.sync_checkpoints")
    op.execute("DROP TABLE dashboard_analytics.rows")
    op.execute("DROP SCHEMA dashboard_analytics")
