/* Drops only the named synthetic fixture in an isolated test database. */
IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51001, 'SQL Server teardown requires dashboard_test_<name>', 1;
GO

IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51001, 'SQL Server teardown requires dashboard_test_<name>', 1;
IF OBJECT_ID(N'synthetic_fixture.v_order_summary', N'V') IS NOT NULL
    DROP VIEW synthetic_fixture.v_order_summary;
IF OBJECT_ID(N'synthetic_fixture.orders', N'U') IS NOT NULL
    DROP TABLE synthetic_fixture.orders;
IF OBJECT_ID(N'synthetic_fixture.accounts', N'U') IS NOT NULL
    DROP TABLE synthetic_fixture.accounts;
GO

IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51001, 'SQL Server teardown requires dashboard_test_<name>', 1;
IF DATABASE_PRINCIPAL_ID(N'dashboard_synthetic_reader') IS NOT NULL
BEGIN
    REVOKE SELECT, INSERT, UPDATE, DELETE ON SCHEMA::synthetic_fixture
        FROM dashboard_synthetic_reader;
END;
GO

IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51001, 'SQL Server teardown requires dashboard_test_<name>', 1;
IF DATABASE_PRINCIPAL_ID(N'dashboard_synthetic_reader') IS NOT NULL
   AND NOT EXISTS (
       SELECT 1 FROM sys.database_role_members
       WHERE role_principal_id = DATABASE_PRINCIPAL_ID(N'dashboard_synthetic_reader')
   )
    DROP ROLE dashboard_synthetic_reader;
GO

IF DB_NAME() NOT LIKE N'dashboard_test[_]_%'
    THROW 51001, 'SQL Server teardown requires dashboard_test_<name>', 1;
IF SCHEMA_ID(N'synthetic_fixture') IS NOT NULL
    EXEC(N'DROP SCHEMA synthetic_fixture');
GO
