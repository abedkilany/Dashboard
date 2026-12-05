/* Synthetic-only fixture. Run manually only in a dedicated local test DB. */
IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51000, 'SQL Server fixture requires dashboard_test_<name>', 1;
GO

IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51000, 'SQL Server fixture requires dashboard_test_<name>', 1;
IF SCHEMA_ID(N'synthetic_fixture') IS NULL
    EXEC(N'CREATE SCHEMA synthetic_fixture');
GO

IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51000, 'SQL Server fixture requires dashboard_test_<name>', 1;
IF OBJECT_ID(N'synthetic_fixture.v_order_summary', N'V') IS NOT NULL
    DROP VIEW synthetic_fixture.v_order_summary;
IF OBJECT_ID(N'synthetic_fixture.orders', N'U') IS NOT NULL
    DROP TABLE synthetic_fixture.orders;
IF OBJECT_ID(N'synthetic_fixture.accounts', N'U') IS NOT NULL
    DROP TABLE synthetic_fixture.accounts;
GO

IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51000, 'SQL Server fixture requires dashboard_test_<name>', 1;
CREATE TABLE synthetic_fixture.accounts (
    account_id int NOT NULL PRIMARY KEY,
    account_name nvarchar(40) NOT NULL,
    region nvarchar(20) NOT NULL
);

CREATE TABLE synthetic_fixture.orders (
    order_id int NOT NULL PRIMARY KEY,
    account_id int NOT NULL,
    order_total decimal(12, 2) NOT NULL,
    order_note nvarchar(80) NULL,
    CONSTRAINT fk_synthetic_orders_account
        FOREIGN KEY (account_id) REFERENCES synthetic_fixture.accounts(account_id)
);

IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51000, 'SQL Server fixture requires dashboard_test_<name>', 1;
INSERT INTO synthetic_fixture.accounts (account_id, account_name, region)
VALUES (101, N'fixture-account-alpha', N'north'),
       (102, N'fixture-account-beta', N'south');

INSERT INTO synthetic_fixture.orders (order_id, account_id, order_total, order_note)
VALUES (1001, 101, 12.50, N'fixture-order-one'),
       (1002, 101, 25.00, NULL),
       (1003, 102, 8.75, N'fixture-order-three');
GO

IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51000, 'SQL Server fixture requires dashboard_test_<name>', 1;
EXEC(N'CREATE VIEW synthetic_fixture.v_order_summary AS
SELECT a.account_id, a.account_name, a.region, COUNT_BIG(o.order_id) AS order_count
FROM synthetic_fixture.accounts AS a
LEFT JOIN synthetic_fixture.orders AS o ON o.account_id = a.account_id
GROUP BY a.account_id, a.account_name, a.region;');
GO

IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51000, 'SQL Server fixture requires dashboard_test_<name>', 1;
IF DATABASE_PRINCIPAL_ID(N'dashboard_synthetic_reader') IS NULL
    EXEC(N'CREATE ROLE dashboard_synthetic_reader');
GRANT SELECT ON SCHEMA::synthetic_fixture TO dashboard_synthetic_reader;
DENY INSERT, UPDATE, DELETE ON SCHEMA::synthetic_fixture TO dashboard_synthetic_reader;
GO
