-- Install after 01_schema.sql, before using 03_batch_control.sql.
-- Copy Avro Body bytes directly; SQL decodes them atomically while sealing.
IF OBJECT_ID(N'staging.capture_raw',N'U') IS NULL
BEGIN
    CREATE TABLE staging.capture_raw (
        raw_id bigint IDENTITY PRIMARY KEY,
        batch_id uniqueidentifier NOT NULL REFERENCES staging.load_batch(batch_id),
        namespace_name nvarchar(256) NULL,
        partition_id int NULL,
        sequence_number bigint NULL,
        body varbinary(max) NULL,
        ingested_at_utc datetime2(7) NOT NULL DEFAULT SYSUTCDATETIME()
    );
    CREATE INDEX IX_capture_raw_batch ON staging.capture_raw(batch_id,raw_id);
END;
IF COL_LENGTH(N'staging.demo_window',N'reason') IS NULL
    ALTER TABLE staging.demo_window ADD reason nvarchar(400) NULL;
GO

CREATE OR ALTER TRIGGER staging.tr_capture_raw_open_batch
ON staging.capture_raw AFTER INSERT,UPDATE,DELETE
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (
        SELECT 1 FROM staging.load_batch b WITH (UPDLOCK,HOLDLOCK)
        JOIN (SELECT batch_id FROM inserted UNION SELECT batch_id FROM deleted) x ON x.batch_id=b.batch_id
        WHERE b.sealed_at_utc IS NOT NULL
    ) THROW 51016, 'Cannot change raw rows after a batch is sealed.', 1;
END;
GO

-- Internal helper; ownership chaining allows the seal procedure to call this.
CREATE OR ALTER PROCEDURE staging.usp_decode_capture @batch_id uniqueidentifier
AS
BEGIN
    SET NOCOUNT ON;
    IF @@TRANCOUNT=0 THROW 51020, 'Decode through staging.usp_seal_file.', 1;
    DECLARE @hub varchar(40);
    SELECT @hub=hub_name FROM staging.load_batch WITH (UPDLOCK,HOLDLOCK)
    WHERE batch_id=@batch_id AND sealed_at_utc IS NULL;
    IF @hub IS NULL THROW 51013, 'Unknown or sealed batch.', 1;
    IF EXISTS (SELECT 1 FROM staging.traffic WHERE batch_id=@batch_id)
       OR EXISTS (SELECT 1 FROM staging.weather WHERE batch_id=@batch_id)
       OR EXISTS (SELECT 1 FROM staging.vehicles WHERE batch_id=@batch_id)
        THROW 51021, 'Use raw Copy or decoded Copy for a file, never both.', 1;

    -- Assign binary directly into a UTF-8 varchar column. An intermediate
    -- varchar under the database's default code page corrupts non-ASCII bytes.
    CREATE TABLE #decoded (
        raw_id bigint NOT NULL PRIMARY KEY,
        namespace_name nvarchar(256),partition_id int,sequence_number bigint,
        bytes varbinary(max),json_utf8 varchar(max) COLLATE Latin1_General_100_BIN2_UTF8,
        json_body nvarchar(max)
    );
    INSERT #decoded(raw_id,namespace_name,partition_id,sequence_number,bytes,json_utf8)
    SELECT r.raw_id,r.namespace_name,r.partition_id,r.sequence_number,b.bytes,b.bytes
    FROM staging.capture_raw r WITH (HOLDLOCK)
    CROSS APPLY (VALUES (CASE WHEN SUBSTRING(r.body,1,3)=0xEFBBBF
                             THEN SUBSTRING(r.body,4,DATALENGTH(r.body)) ELSE r.body END)) b(bytes)
    WHERE r.batch_id=@batch_id;
    UPDATE #decoded SET json_body=CONVERT(nvarchar(max),json_utf8);
    IF EXISTS (
        SELECT 1 FROM #decoded
        WHERE bytes IS NULL OR ISJSON(json_body,OBJECT)<>1
          OR CONVERT(varbinary(max),CONVERT(varchar(max),json_body COLLATE Latin1_General_100_BIN2_UTF8))<>bytes
    ) THROW 51022, 'Capture Body must be a valid UTF-8 JSON object. Batch stays open.', 1;

    IF @hub='traffic_events'
        INSERT staging.traffic(batch_id,namespace_name,partition_id,sequence_number,event_time,corridor_id,city,
                               current_speed_kmh,free_flow_speed_kmh,current_travel_time_sec,free_flow_travel_time_sec)
        SELECT @batch_id,d.namespace_name,d.partition_id,d.sequence_number,j.*
        FROM #decoded d CROSS APPLY OPENJSON(d.json_body) WITH (
            event_time nvarchar(100),corridor_id nvarchar(4000),city nvarchar(4000),
            current_speed_kmh nvarchar(4000),free_flow_speed_kmh nvarchar(4000),
            current_travel_time_sec nvarchar(4000),free_flow_travel_time_sec nvarchar(4000)
        ) j ORDER BY d.raw_id;
    ELSE IF @hub='weather_events'
        INSERT staging.weather(batch_id,namespace_name,partition_id,sequence_number,event_time,city,
                               temperature_c,wind_speed_kmh,precipitation_mm,weather_code)
        SELECT @batch_id,d.namespace_name,d.partition_id,d.sequence_number,j.*
        FROM #decoded d CROSS APPLY OPENJSON(d.json_body) WITH (
            event_time nvarchar(100),city nvarchar(4000),temperature_c nvarchar(4000),
            wind_speed_kmh nvarchar(4000),precipitation_mm nvarchar(4000),weather_code nvarchar(4000)
        ) j ORDER BY d.raw_id;
    ELSE IF @hub='vehicle_position_events'
        INSERT staging.vehicles(batch_id,namespace_name,partition_id,sequence_number,event_time,vehicle_id,corridor_id,
                                lat,lon,speed_kmh,heading_deg)
        SELECT @batch_id,d.namespace_name,d.partition_id,d.sequence_number,j.*
        FROM #decoded d CROSS APPLY OPENJSON(d.json_body) WITH (
            event_time nvarchar(100),vehicle_id nvarchar(4000),corridor_id nvarchar(4000),
            lat nvarchar(4000),lon nvarchar(4000),speed_kmh nvarchar(4000),heading_deg nvarchar(4000)
        ) j ORDER BY d.raw_id;
END;
GO
