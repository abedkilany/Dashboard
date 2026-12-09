"""Add tenant-bound opaque bearer sessions for the synthetic pilot.

Revision ID: 0004_opaque_sessions
Revises: 0003_subject_memberships
"""

from alembic import op

revision = "0004_opaque_sessions"
down_revision = "0003_subject_memberships"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Store token digests only and constrain app access with forced RLS."""
    op.execute(
        """
        CREATE TABLE dashboard_metadata.auth_sessions (
            session_id uuid PRIMARY KEY,
            tenant_id uuid NOT NULL
                REFERENCES dashboard_metadata.tenants (tenant_id),
            subject_ref text NOT NULL CHECK (length(btrim(subject_ref)) > 0),
            token_digest varchar(64) NOT NULL UNIQUE
                CHECK (token_digest ~ '^[0-9a-f]{64}$'),
            issued_by_ref text NOT NULL CHECK (length(btrim(issued_by_ref)) > 0),
            issued_at timestamptz NOT NULL DEFAULT now(),
            expires_at timestamptz NOT NULL,
            revoked_at timestamptz,
            CHECK (expires_at > issued_at),
            CHECK (revoked_at IS NULL OR revoked_at >= issued_at)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_auth_sessions_subject_tenant "
        "ON dashboard_metadata.auth_sessions (tenant_id, subject_ref, expires_at DESC)"
    )
    op.execute("ALTER TABLE dashboard_metadata.auth_sessions ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE dashboard_metadata.auth_sessions FORCE ROW LEVEL SECURITY")
    # Authentication starts before a tenant scope exists. The backend sets a
    # one-request digest selector derived from the supplied bearer. Bootstrap
    # administration is separately role-gated and never exposed over HTTP.
    op.execute(
        """
        CREATE POLICY auth_session_digest_scope
        ON dashboard_metadata.auth_sessions
        USING (
            token_digest = NULLIF(current_setting('app.session_token_digest', true), '')
            OR current_user = 'dashboard_bootstrap'
        )
        WITH CHECK (
            token_digest = NULLIF(current_setting('app.session_token_digest', true), '')
            OR current_user = 'dashboard_bootstrap'
        )
        """
    )
    op.execute("GRANT SELECT ON dashboard_metadata.auth_sessions TO dashboard_app")
    op.execute(
        "GRANT UPDATE (revoked_at) ON dashboard_metadata.auth_sessions TO dashboard_app"
    )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE ON dashboard_metadata.auth_sessions TO dashboard_bootstrap"
    )

    op.execute(
        """
        CREATE TABLE dashboard_metadata.source_configurations (
            tenant_id uuid NOT NULL REFERENCES dashboard_metadata.tenants (tenant_id),
            source_id text NOT NULL CHECK (source_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'),
            display_name text NOT NULL CHECK (length(btrim(display_name)) BETWEEN 1 AND 160),
            engine text NOT NULL CHECK (engine ~ '^[a-z][a-z0-9_-]{0,63}$'),
            secret_ref text NOT NULL CHECK (secret_ref ~ '^secret://[A-Za-z0-9._/-]+$'),
            read_only boolean NOT NULL CHECK (read_only),
            revision integer NOT NULL CHECK (revision >= 1),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, source_id)
        )
        """
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.tenant_roles ("
        "tenant_id uuid NOT NULL REFERENCES dashboard_metadata.tenants(tenant_id), "
        "role_ref text NOT NULL CHECK (role_ref ~ '^[A-Za-z0-9._:-]{1,96}$'), "
        "created_at timestamptz NOT NULL DEFAULT now(), "
        "PRIMARY KEY (tenant_id, role_ref))"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.subject_role_memberships ("
        "tenant_id uuid NOT NULL, subject_ref text NOT NULL CHECK (length(btrim(subject_ref)) > 0), "
        "role_ref text NOT NULL, active boolean NOT NULL DEFAULT true, "
        "updated_at timestamptz NOT NULL DEFAULT now(), "
        "PRIMARY KEY (tenant_id, subject_ref, role_ref), "
        "FOREIGN KEY (tenant_id, role_ref) REFERENCES dashboard_metadata.tenant_roles(tenant_id, role_ref))"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.source_role_grants ("
        "tenant_id uuid NOT NULL, role_ref text NOT NULL, source_id text NOT NULL, "
        "action text NOT NULL CHECK (action IN ('bind', 'resolve', 'mapping.approve', 'mapping.reject')), "
        "granted boolean NOT NULL DEFAULT true, updated_at timestamptz NOT NULL DEFAULT now(), "
        "PRIMARY KEY (tenant_id, role_ref, source_id, action), "
        "FOREIGN KEY (tenant_id, role_ref) REFERENCES dashboard_metadata.tenant_roles(tenant_id, role_ref))"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.resource_role_grants ("
        "tenant_id uuid NOT NULL, role_ref text NOT NULL, resource_type text NOT NULL, "
        "resource_id text NOT NULL, action text NOT NULL, granted boolean NOT NULL DEFAULT true, "
        "revision integer NOT NULL DEFAULT 1 CHECK (revision >= 1), updated_at timestamptz NOT NULL DEFAULT now(), "
        "PRIMARY KEY (tenant_id, role_ref, resource_type, resource_id, action), "
        "FOREIGN KEY (tenant_id, role_ref) REFERENCES dashboard_metadata.tenant_roles(tenant_id, role_ref))"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.dataset_role_grants ("
        "tenant_id uuid NOT NULL, role_ref text NOT NULL, source_id text NOT NULL, dataset_id text NOT NULL, "
        "action text NOT NULL CHECK (action IN ('read', 'query', 'write_analytical')), "
        "grant_id uuid NOT NULL, granted boolean NOT NULL DEFAULT true, "
        "revision integer NOT NULL DEFAULT 1 CHECK (revision >= 1), updated_at timestamptz NOT NULL DEFAULT now(), "
        "PRIMARY KEY (tenant_id, role_ref, source_id, dataset_id, action), "
        "FOREIGN KEY (tenant_id, role_ref) REFERENCES dashboard_metadata.tenant_roles(tenant_id, role_ref))"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.semantic_model_heads ("
        "tenant_id uuid NOT NULL REFERENCES dashboard_metadata.tenants(tenant_id), "
        "model_id text NOT NULL CHECK (model_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'), "
        "current_revision integer NOT NULL CHECK (current_revision >= 1), "
        "updated_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (tenant_id, model_id))"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.semantic_model_revisions ("
        "tenant_id uuid NOT NULL, model_id text NOT NULL, revision integer NOT NULL CHECK (revision >= 1), "
        "definition jsonb NOT NULL CHECK (jsonb_typeof(definition) = 'object'), "
        "created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (tenant_id, model_id, revision), "
        "FOREIGN KEY (tenant_id, model_id) REFERENCES dashboard_metadata.semantic_model_heads(tenant_id, model_id) ON DELETE CASCADE)"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.kpi_definitions ("
        "tenant_id uuid NOT NULL REFERENCES dashboard_metadata.tenants(tenant_id), "
        "kpi_id text NOT NULL CHECK (kpi_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'), "
        "version integer NOT NULL CHECK (version >= 1), definition jsonb NOT NULL CHECK (jsonb_typeof(definition) = 'object'), "
        "created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (tenant_id, kpi_id, version))"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.mapping_revisions ("
        "tenant_id uuid NOT NULL REFERENCES dashboard_metadata.tenants(tenant_id), "
        "mapping_id text NOT NULL, source_id text NOT NULL, source_revision integer NOT NULL CHECK (source_revision >= 1), "
        "object_id text NOT NULL, field_id text NOT NULL, schema_fingerprint text NOT NULL, target_id text NOT NULL, "
        "method text NOT NULL CHECK (method IN ('manual','ai_suggested')), revision integer NOT NULL CHECK (revision >= 1), "
        "parent_revision integer, created_by text NOT NULL, created_at timestamptz NOT NULL, "
        "initial_state text NOT NULL CHECK (initial_state IN ('draft','suggested')), "
        "provider_id text, model_id text, template_version text, input_fingerprint text, suggestion_id text, request_id text, "
        "PRIMARY KEY (tenant_id,mapping_id,revision), "
        "CHECK ((revision = 1 AND parent_revision IS NULL) OR (revision > 1 AND parent_revision = revision - 1)))"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_mapping_create_receipt ON dashboard_metadata.mapping_revisions "
        "(tenant_id, source_id, request_id, mapping_id) WHERE request_id IS NOT NULL"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.mapping_decisions ("
        "tenant_id uuid NOT NULL, mapping_id text NOT NULL, revision integer NOT NULL, "
        "source_id text NOT NULL, source_revision integer NOT NULL CHECK (source_revision >= 1), target_id text NOT NULL, "
        "action text NOT NULL CHECK (action IN ('mapping.approve','mapping.reject')), "
        "resulting_state text NOT NULL CHECK (resulting_state IN ('approved','rejected')), "
        "expected_token text NOT NULL, actor_subject text NOT NULL, occurred_at timestamptz NOT NULL, "
        "request_id text NOT NULL, reason_code text, PRIMARY KEY (tenant_id,mapping_id,revision), "
        "FOREIGN KEY (tenant_id,mapping_id,revision) REFERENCES dashboard_metadata.mapping_revisions(tenant_id,mapping_id,revision))"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.mapping_create_requests ("
        "tenant_id uuid NOT NULL REFERENCES dashboard_metadata.tenants(tenant_id), source_id text NOT NULL, "
        "request_id text NOT NULL, request_fingerprint text NOT NULL, reservation_token text, "
        "lease_expires_at timestamptz, state text NOT NULL CHECK (state IN ('acquired','completed','fenced')), "
        "created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (tenant_id,source_id,request_id))"
    )
    op.execute(
        "CREATE TABLE dashboard_metadata.source_catalog_fields ("
        "tenant_id uuid NOT NULL REFERENCES dashboard_metadata.tenants(tenant_id), source_id text NOT NULL, "
        "source_revision integer NOT NULL CHECK (source_revision >= 1), object_id text NOT NULL, field_id text NOT NULL, "
        "schema_fingerprint text NOT NULL, schema_name text NOT NULL, object_name text NOT NULL, object_type text NOT NULL, "
        "field_name text NOT NULL, native_type text NOT NULL, nullable boolean NOT NULL, "
        "row_query_supported boolean NOT NULL, observed_at timestamptz NOT NULL DEFAULT now(), "
        "PRIMARY KEY (tenant_id,source_id,source_revision,object_id,field_id))"
    )
    for table in (
        "source_configurations",
        "tenant_roles",
        "subject_role_memberships",
        "source_role_grants",
        "resource_role_grants",
        "dataset_role_grants",
        "semantic_model_heads",
        "semantic_model_revisions",
        "kpi_definitions",
        "mapping_revisions",
        "mapping_decisions",
        "mapping_create_requests",
        "source_catalog_fields",
    ):
        op.execute(f"ALTER TABLE dashboard_metadata.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE dashboard_metadata.{table} FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY tenant_source_scope ON dashboard_metadata.source_configurations "
        "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap') "
        "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap')"
    )
    op.execute(
        "CREATE POLICY tenant_role_scope ON dashboard_metadata.tenant_roles "
        "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap') "
        "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap')"
    )
    op.execute(
        "CREATE POLICY subject_role_scope ON dashboard_metadata.subject_role_memberships "
        "USING ((tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid AND subject_ref = NULLIF(current_setting('app.subject_ref', true), '')) OR current_user = 'dashboard_bootstrap') "
        "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap')"
    )
    op.execute(
        "CREATE POLICY source_role_grant_scope ON dashboard_metadata.source_role_grants "
        "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap') "
        "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap')"
    )
    for table in ("resource_role_grants", "dataset_role_grants"):
        op.execute(
            f"CREATE POLICY {table}_scope ON dashboard_metadata.{table} "
            "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap') "
            "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap')"
        )
    for table in (
        "semantic_model_heads",
        "semantic_model_revisions",
        "kpi_definitions",
        "mapping_revisions",
        "mapping_decisions",
        "mapping_create_requests",
        "source_catalog_fields",
    ):
        op.execute(
            f"CREATE POLICY {table}_scope ON dashboard_metadata.{table} "
            "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap') "
            "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid OR current_user = 'dashboard_bootstrap')"
        )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON dashboard_metadata.source_configurations TO dashboard_app"
    )
    op.execute("GRANT SELECT ON dashboard_metadata.tenant_roles TO dashboard_app")
    op.execute("GRANT SELECT ON dashboard_metadata.subject_role_memberships TO dashboard_app")
    op.execute("GRANT SELECT ON dashboard_metadata.source_role_grants TO dashboard_app")
    op.execute("GRANT SELECT ON dashboard_metadata.resource_role_grants TO dashboard_app")
    op.execute("GRANT SELECT ON dashboard_metadata.dataset_role_grants TO dashboard_app")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE ON dashboard_metadata.semantic_model_heads TO dashboard_app"
    )
    op.execute(
        "GRANT SELECT, INSERT ON dashboard_metadata.semantic_model_revisions TO dashboard_app"
    )
    op.execute(
        "GRANT SELECT, INSERT ON dashboard_metadata.kpi_definitions TO dashboard_app"
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON dashboard_metadata.mapping_create_requests TO dashboard_app")
    op.execute("GRANT SELECT, INSERT ON dashboard_metadata.mapping_revisions TO dashboard_app")
    op.execute("GRANT SELECT, INSERT ON dashboard_metadata.mapping_decisions TO dashboard_app")
    op.execute("GRANT SELECT, INSERT ON dashboard_metadata.source_catalog_fields TO dashboard_app")
    for table in (
        "source_configurations",
        "tenant_roles",
        "subject_role_memberships",
        "source_role_grants",
        "resource_role_grants",
        "dataset_role_grants",
        "semantic_model_heads",
        "semantic_model_revisions",
        "kpi_definitions",
        "mapping_create_requests",
        "mapping_decisions",
        "mapping_revisions",
        "source_catalog_fields",
    ):
        op.execute(
            f"GRANT SELECT, INSERT, UPDATE, DELETE "
            f"ON dashboard_metadata.{table} TO dashboard_bootstrap"
        )
    op.execute("GRANT USAGE ON SCHEMA dashboard_metadata TO dashboard_bootstrap")
    op.execute(
        "GRANT INSERT ON dashboard_metadata.audit_events TO dashboard_bootstrap"
    )
    op.execute(
        "ALTER DEFAULT PRIVILEGES FOR ROLE dashboard_migrator "
        "IN SCHEMA dashboard_metadata REVOKE ALL ON TABLES FROM PUBLIC"
    )
    op.execute("GRANT USAGE ON SCHEMA dashboard_metadata TO dashboard_bootstrap")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE ON dashboard_metadata.tenants TO dashboard_bootstrap"
    )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE "
        "ON dashboard_metadata.tenant_memberships TO dashboard_bootstrap"
    )
    op.execute(
        "GRANT INSERT ON dashboard_metadata.audit_events TO dashboard_bootstrap"
    )


def downgrade() -> None:
    """Remove only R20 metadata introduced by this revision."""
    for table in (
        "kpi_definitions",
        "semantic_model_revisions",
        "semantic_model_heads",
        "dataset_role_grants",
        "resource_role_grants",
        "source_catalog_fields",
        "mapping_create_requests",
        "mapping_decisions",
        "mapping_revisions",
        "source_role_grants",
        "subject_role_memberships",
        "tenant_roles",
        "source_configurations",
        "auth_sessions",
    ):
        op.execute(f"DROP TABLE dashboard_metadata.{table}")
