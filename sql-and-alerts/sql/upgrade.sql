-- SQLCMD mode. Run from this SQL folder; preserve existing tables and facts.
:On Error exit
SET XACT_ABORT ON;
IF OBJECT_ID(N'staging.load_batch',N'U') IS NULL
    THROW 51028,'Not installed. Use install.sql on a prepared fresh database.',1;
BEGIN TRANSACTION;
GO
:r 08_raw_capture.sql
GO
:r 12_independent_stars.sql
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
