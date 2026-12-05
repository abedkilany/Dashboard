-- SYNTHETIC FIXTURE ONLY. Authoring artifact; NOT RUN during W02 development.
-- Values below are fabricated test inputs, including an injection-shaped literal.

\set ON_ERROR_STOP on

DO $$
BEGIN
    IF current_database() !~ '^dashboard_test_[a-z0-9][a-z0-9_]*$' THEN
        RAISE EXCEPTION 'connector fixture requires a dashboard_test_* database';
    END IF;
END
$$;

INSERT INTO connector_fixture.accounts (account_id, account_code, display_name, notes)
VALUES
    (1, 'SYN-ACCOUNT-001', 'Synthetic North', NULL),
    (2, 'SYN-ACCOUNT-002', 'Synthetic South', 'fixture note')
ON CONFLICT (account_id) DO NOTHING;

INSERT INTO connector_fixture.orders
    (order_id, account_id, external_ref, status, total_amount, created_at, optional_note)
VALUES
    (101, 1, 'SYN-ORDER-101', 'open', 125.50, '2026-01-15T12:00:00Z', NULL),
    (102, 1, 'SYN-ORDER-102', 'closed', 0.00, '2026-01-16T12:00:00Z',
     'synthetic filter: x'' OR TRUE; DROP TABLE orders; --'),
    (201, 2, 'SYN-ORDER-201', 'void', 9.99, '2026-01-17T12:00:00Z', 'synthetic')
ON CONFLICT (order_id) DO NOTHING;

INSERT INTO connector_fixture.order_lines
    (order_id, line_number, item_code, quantity, unit_amount)
VALUES
    (101, 1, 'SYN-ITEM-A', 2, 25.25),
    (101, 2, 'SYN-ITEM-B', 3, 25.00),
    (102, 1, 'SYN-ITEM-C', 1, 0.00)
ON CONFLICT (order_id, line_number) DO NOTHING;

INSERT INTO connector_fixture.permission_probe (probe_id, synthetic_value)
VALUES (1, 'synthetic-denied-object')
ON CONFLICT (probe_id) DO NOTHING;

INSERT INTO connector_fixture."select" (row_id, "MixedCase")
VALUES (1, 'synthetic-quoted-identifier')
ON CONFLICT (row_id) DO NOTHING;

-- Keep identity defaults deterministic after explicit synthetic seed identifiers.
SELECT setval(
    pg_get_serial_sequence('connector_fixture.accounts', 'account_id'),
    COALESCE((SELECT max(account_id) FROM connector_fixture.accounts), 1),
    EXISTS (SELECT 1 FROM connector_fixture.accounts)
);
SELECT setval(
    pg_get_serial_sequence('connector_fixture.orders', 'order_id'),
    COALESCE((SELECT max(order_id) FROM connector_fixture.orders), 1),
    EXISTS (SELECT 1 FROM connector_fixture.orders)
);
