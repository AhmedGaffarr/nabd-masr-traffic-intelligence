-- SQLCMD mode. Run from this SQL folder; fresh installation only.
-- sqlcmd -S <server> -d <database> <authentication> -b -i install.sql
:On Error exit
SET XACT_ABORT ON;
IF OBJECT_ID(N'staging.load_batch',N'U') IS NOT NULL
    THROW 51028,'Already installed. Use upgrade.sql instead.',1;
IF DATABASE_PRINCIPAL_ID(N'syn-traffic-intelligence') IS NULL
    THROW 51023,'Provision the verified Synapse database identity first.',1;
IF OBJECT_ID(N'dbo.dim_corridors',N'U') IS NULL
   OR OBJECT_ID(N'dbo.live_traffic_status',N'U') IS NULL
   OR OBJECT_ID(N'dbo.live_weather',N'U') IS NULL
   OR OBJECT_ID(N'dbo.live_vehicles',N'U') IS NULL
    THROW 51029,'Provision the Roadmap reference and live tables first.',1;
BEGIN TRANSACTION;
GO
:r 01_schema.sql
GO
:r 08_raw_capture.sql
GO
:r 02_load.sql
GO
:r 03_batch_control.sql
GO
:r 10_demo_control.sql
GO
:r 07_synapse_permissions.sql
GO
:r analytics_views.sql
GO
COMMIT;
GO
-- Historical cutover and local fixtures are deliberately separate entry points.
