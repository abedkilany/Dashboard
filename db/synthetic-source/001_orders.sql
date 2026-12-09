-- Synthetic, read-only source fixture. Values are fictional and deterministic.
CREATE TABLE IF NOT EXISTS public.orders (
    order_id text PRIMARY KEY,
    ordered_at timestamptz NOT NULL,
    region text NOT NULL,
    amount numeric(12, 2) NOT NULL CHECK (amount >= 0)
);

INSERT INTO public.orders (order_id, ordered_at, region, amount) VALUES
    ('syn-order-001', '2026-01-01T10:00:00Z', 'north', 120.00),
    ('syn-order-002', '2026-01-02T10:00:00Z', 'south', 80.00),
    ('syn-order-003', '2026-01-03T10:00:00Z', 'north', 50.00)
ON CONFLICT (order_id) DO NOTHING;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'dashboard_source_reader') THEN
        CREATE ROLE dashboard_source_reader NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;
END
$$;
GRANT CONNECT ON DATABASE dashboard_synthetic_source TO dashboard_source_reader;
GRANT USAGE ON SCHEMA public TO dashboard_source_reader;
GRANT SELECT ON public.orders TO dashboard_source_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT ON TABLES TO dashboard_source_reader;
