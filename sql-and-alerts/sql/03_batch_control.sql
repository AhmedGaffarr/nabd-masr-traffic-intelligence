-- A Copy activity must finish successfully before sealing. Use a sink that
-- fires the staging triggers, or make Synapse the sole staging writer.
CREATE OR ALTER PROCEDURE staging.usp_begin_file
    @hub_name varchar(40), @capture_file nvarchar(1024)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    IF @@TRANCOUNT <> 0 THROW 51017, 'Call this procedure outside another transaction.', 1;
    IF NULLIF(LTRIM(RTRIM(@capture_file)), '') IS NULL
        THROW 51018, 'A canonical Capture file URI is required.', 1;

    -- Store one unsigned relative identity for all supported storage URI forms.
    SET @capture_file = LTRIM(RTRIM(@capture_file));
    IF CHARINDEX('?', @capture_file)>0 OR CHARINDEX('#', @capture_file)>0
        THROW 51018, 'Capture identity must not contain a query or fragment.', 1;
    DECLARE @blob nvarchar(200)=N'https://adlstrafficintelligence.blob.core.windows.net/trafficdata/',
            @dfs nvarchar(200)=N'https://adlstrafficintelligence.dfs.core.windows.net/trafficdata/',
            @abfss nvarchar(200)=N'abfss://trafficdata@adlstrafficintelligence.dfs.core.windows.net/';
    IF LEFT(@capture_file,LEN(@blob))=@blob SET @capture_file=SUBSTRING(@capture_file,LEN(@blob)+1,1024);
    ELSE IF LEFT(@capture_file,LEN(@dfs))=@dfs SET @capture_file=SUBSTRING(@capture_file,LEN(@dfs)+1,1024);
    ELSE IF LEFT(@capture_file,LEN(@abfss))=@abfss SET @capture_file=SUBSTRING(@capture_file,LEN(@abfss)+1,1024);
    ELSE IF CHARINDEX('://',@capture_file)>0
        THROW 51018, 'Expected the project trafficdata storage container.', 1;
    IF LEFT(@capture_file,1) IN ('/',N'\') OR CHARINDEX(N'\',@capture_file)>0
       OR CHARINDEX('//',@capture_file)>0
        THROW 51018, 'Use a relative Capture path without leading, repeated or backslash separators.', 1;
    IF LEFT(@capture_file,4)='raw/'
    BEGIN
        DECLARE @ns_end int=CHARINDEX('/',@capture_file,5), @hub_end int;
        SET @hub_end=CHARINDEX('/',@capture_file,@ns_end+1);
        IF @ns_end<=5 OR @hub_end<=@ns_end+1
            THROW 51018, 'Invalid Capture path.', 1;
        IF SUBSTRING(@capture_file,@ns_end+1,@hub_end-@ns_end-1) COLLATE Latin1_General_100_BIN2 <> @hub_name
            THROW 51019, 'Capture path does not match the requested hub.', 1;
    END;

    DECLARE @file_key binary(32) = HASHBYTES('SHA2_256', @capture_file),
            @batch_id uniqueidentifier, @existing_hub varchar(40);
    BEGIN TRY
        BEGIN TRANSACTION;
        SELECT @batch_id = batch_id, @existing_hub = hub_name
        FROM staging.load_batch WITH (UPDLOCK, HOLDLOCK) WHERE file_key = @file_key;
        IF @batch_id IS NULL
        BEGIN
            SET @batch_id = NEWID();
            INSERT staging.load_batch(batch_id, hub_name, capture_file, file_key)
            VALUES (@batch_id, @hub_name, @capture_file, @file_key);
        END
        ELSE IF @existing_hub <> @hub_name OR @hub_name IS NULL
            THROW 51019, 'The Capture file is already assigned to another hub.', 1;
        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        THROW;
    END CATCH;

    SELECT batch_id, sealed_at_utc, completed_at_utc
    FROM staging.load_batch WHERE batch_id = @batch_id;
END;
GO

CREATE OR ALTER PROCEDURE staging.usp_seal_file @batch_id uniqueidentifier
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    IF @@TRANCOUNT <> 0 THROW 51017, 'Call sealing outside another transaction.', 1;
    BEGIN TRY
        BEGIN TRANSACTION;
        DECLARE @sealed datetime2(7), @found uniqueidentifier;
        SELECT @found=batch_id, @sealed=sealed_at_utc
        FROM staging.load_batch WITH (UPDLOCK,HOLDLOCK) WHERE batch_id=@batch_id;
        IF @found IS NULL THROW 51013, 'Unknown batch.', 1;
        IF @sealed IS NULL
        BEGIN
            IF EXISTS (SELECT 1 FROM staging.capture_raw WHERE batch_id=@batch_id)
                EXEC staging.usp_decode_capture @batch_id;
            UPDATE staging.load_batch SET sealed_at_utc=SYSUTCDATETIME() WHERE batch_id=@batch_id;
        END;
        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        THROW;
    END CATCH;
END;
GO

CREATE OR ALTER TRIGGER staging.tr_traffic_open_batch
ON staging.traffic
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (
        SELECT 1 FROM staging.load_batch b WITH (UPDLOCK, HOLDLOCK)
        JOIN (SELECT batch_id FROM inserted UNION SELECT batch_id FROM deleted) x ON x.batch_id = b.batch_id
        WHERE b.sealed_at_utc IS NOT NULL
    ) THROW 51016, 'Cannot change staging rows after a batch is sealed.', 1;
END;
GO

CREATE OR ALTER TRIGGER staging.tr_weather_open_batch
ON staging.weather
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (
        SELECT 1 FROM staging.load_batch b WITH (UPDLOCK, HOLDLOCK)
        JOIN (SELECT batch_id FROM inserted UNION SELECT batch_id FROM deleted) x ON x.batch_id = b.batch_id
        WHERE b.sealed_at_utc IS NOT NULL
    ) THROW 51016, 'Cannot change staging rows after a batch is sealed.', 1;
END;
GO

CREATE OR ALTER TRIGGER staging.tr_vehicles_open_batch
ON staging.vehicles
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (
        SELECT 1 FROM staging.load_batch b WITH (UPDLOCK, HOLDLOCK)
        JOIN (SELECT batch_id FROM inserted UNION SELECT batch_id FROM deleted) x ON x.batch_id = b.batch_id
        WHERE b.sealed_at_utc IS NOT NULL
    ) THROW 51016, 'Cannot change staging rows after a batch is sealed.', 1;
END;
GO
