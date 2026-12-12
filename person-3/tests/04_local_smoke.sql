-- Run only in a disposable local database with the Roadmap corridor reference table.
SET NOCOUNT ON;
IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%'
    THROW 51115, 'Use a disposable database named traffic_p3_test_<suffix>.', 1;
DECLARE @traffic uniqueidentifier = NEWID(), @weather uniqueidentifier = NEWID(),
        @vehicle uniqueidentifier = NEWID(), @late uniqueidentifier = NEWID(),
        @wrong uniqueidentifier = NEWID();

INSERT staging.load_batch(batch_id, hub_name, capture_file, file_key)
SELECT id, hub, uri, HASHBYTES('SHA2_256', uri) FROM (VALUES
(@traffic,'traffic_events','local/traffic/one.avro'),
(@weather,'weather_events','local/weather/one.avro'),
(@vehicle,'vehicle_position_events','local/vehicles/one.avro'),
(@late,'traffic_events','local/traffic/late.avro'),
(@wrong,'traffic_events',N'local/traffic/wrong.avro')
) files(id,hub,uri);

-- Same file name returns the same registration.
EXEC staging.usp_begin_file 'traffic_events', 'local/traffic/one.avro';
EXEC staging.usp_begin_file 'weather_events', 'local/weather/new.avro';
EXEC staging.usp_begin_file 'weather_events', 'local/weather/new.avro';
IF NOT EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id = @traffic AND capture_file = 'local/traffic/one.avro')
   OR (SELECT COUNT(*) FROM staging.load_batch WHERE capture_file = 'local/weather/new.avro') <> 1
    THROW 51100, 'Manifest did not reuse the file registration.', 1;

INSERT staging.demo_window(corridor_id, start_utc, end_utc)
VALUES ('ring_road','2026-12-04T16:00:00','2026-12-04T16:01:00');

INSERT staging.traffic(batch_id,namespace_name,partition_id,sequence_number,event_time,corridor_id,city,
                       current_speed_kmh,free_flow_speed_kmh,current_travel_time_sec,free_flow_travel_time_sec)
VALUES (@traffic,'local',0,10,'2026-12-04T15:15:00Z','ring_road','Cairo',12.4,70,500,150),
       (@traffic,'local',0,10,'2026-12-04T15:15:00Z','ring_road','Cairo',24.5,70,500,150),
       (@traffic,'local',0,11,'2026-12-04T15:16:00Z','ring_road','Cairo',10,70,400,0),
       (@traffic,'local',0,12,'2026-12-04T16:00:00Z','ring_road','Cairo',10,70,400,150),
       (@traffic,'local',0,13,'2026-12-04T16:01:00+02:00','ring_road','Cairo',10,70,400,150),
       (@traffic,'local',0,14,'2026-12-04T16:01:00Z','ring_road','Cairo',24.5,70,420,150),
       (@late,'local',0,10,'2026-12-04T15:15:00Z','ring_road','Cairo',12.4,70,500,150),
       (@late,'local',0,4,'2026-12-03T14:15:00.1234567Z','ring_road','Cairo',45,70,145,150);

INSERT staging.weather(batch_id,namespace_name,partition_id,sequence_number,event_time,city,
                       temperature_c,wind_speed_kmh,precipitation_mm,weather_code)
VALUES (@weather,'local',0,10,'2026-12-04T15:14:00Z','Cairo','24',15,0,0),
       (@weather,'local',0,11,'2026-12-04T15:14:30Z','Cairo','bad',15,0,0),
       (@wrong,'local',0,15,'2026-12-04T15:14:00Z','Cairo','24',15,0,0);

INSERT staging.vehicles(batch_id,namespace_name,partition_id,sequence_number,event_time,
                        vehicle_id,corridor_id,lat,lon,speed_kmh,heading_deg)
VALUES (@vehicle,'local',0,10,'2026-12-04T15:15:05Z','BUS_04','ring_road',30,31,18,92),
       (@vehicle,'local',0,11,'2026-12-04T15:15:06Z','BUS_04','ring_road',200,31,18,92),
       (@vehicle,'local',0,12,'2026-12-04T16:00:30Z','BUS_04','ring_road',30,31,18,92);

BEGIN TRY
    EXEC dwh.usp_load_facts @traffic;
    THROW 51101, 'Unsealed batch was accepted.', 1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER() <> 51014 THROW;
END CATCH;

EXEC staging.usp_seal_file @traffic;
EXEC staging.usp_seal_file @weather;
EXEC staging.usp_seal_file @vehicle;
EXEC staging.usp_seal_file @late;
EXEC staging.usp_seal_file @wrong;

BEGIN TRY
    UPDATE staging.traffic SET city = 'changed' WHERE batch_id = @traffic;
    THROW 51102, 'Sealed batch rows were editable.', 1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER() <> 51016 THROW;
END CATCH;

EXEC dwh.usp_load_facts @traffic;
EXEC dwh.usp_load_facts @weather;
EXEC dwh.usp_load_facts @vehicle;
EXEC dwh.usp_load_facts @late;
EXEC dwh.usp_load_facts @traffic;

IF NOT EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id=@traffic
               AND inserted_rows=2 AND rejected_rows=2 AND excluded_rows=1 AND duplicate_rows=1)
    THROW 51103, 'Unexpected traffic batch counts.', 1;
IF NOT EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id=@late AND inserted_rows=1 AND duplicate_rows=1)
    THROW 51104, 'Late-event or cross-file deduplication failed.', 1;
IF NOT EXISTS (SELECT 1 FROM dwh.fact_traffic WHERE sequence_number=10
               AND status_label='Gridlock' AND ABS(congestion_index - 350.0/150) < 0.000001)
    THROW 51105, 'Congestion formula or Gridlock priority mismatch.', 1;
IF NOT EXISTS (SELECT 1 FROM dwh.fact_traffic WHERE sequence_number=14 AND status_label='Severe')
    THROW 51106, 'The demo window end must be exclusive.', 1;
IF (SELECT COUNT(*) FROM dwh.fact_traffic) <> 3 OR (SELECT COUNT(*) FROM dwh.fact_weather) <> 1
   OR (SELECT COUNT(*) FROM dwh.fact_vehicle_positions) <> 1
   OR (SELECT COUNT(*) FROM staging.rejected_event) <> 4
    THROW 51107, 'Unexpected fact or rejection counts.', 1;
IF NOT EXISTS (
    SELECT 1 FROM dwh.fact_vehicle_positions f JOIN dwh.dim_vehicle_date d ON d.date_key=f.date_key
    JOIN dwh.dim_vehicle_time t ON t.time_key=f.time_key JOIN dwh.dim_vehicle v ON v.vehicle_key=f.vehicle_key
    WHERE d.day_of_week=6 AND t.hour_utc=15 AND v.vehicle_id='BUS_04'
)
    THROW 51108, 'Dimension keys or UTC calendar are incorrect.', 1;

BEGIN TRY
    EXEC dwh.usp_load_facts @wrong;
    THROW 51109, 'Cross-hub staging was accepted.', 1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER() <> 51015 THROW;
END CATCH;
IF EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id=@wrong AND completed_at_utc IS NOT NULL)
    THROW 51110, 'A failed batch was marked complete.', 1;

-- Force an error after dimensions/rejections have had a chance to change.
DECLARE @rollback uniqueidentifier=NEWID();
INSERT staging.load_batch(batch_id,hub_name,capture_file,file_key)
VALUES (@rollback,'traffic_events',N'local/traffic/rollback.avro',HASHBYTES('SHA2_256',N'local/traffic/rollback.avro'));
INSERT staging.traffic(batch_id,namespace_name,partition_id,sequence_number,event_time,corridor_id,city,
                       current_speed_kmh,free_flow_speed_kmh,current_travel_time_sec,free_flow_travel_time_sec)
VALUES (@rollback,'local',0,1000,'2026-11-28T15:15:00Z','ring_road','Cairo',12,70,300,150),
       (@rollback,'local',0,1001,'2026-11-28T15:16:00Z','ring_road','Cairo',12,70,300,0);
EXEC staging.usp_seal_file @rollback;
EXEC (N'CREATE TRIGGER dwh.tr_smoke_rollback ON dwh.fact_traffic AFTER INSERT AS
BEGIN
    IF EXISTS (SELECT 1 FROM inserted WHERE sequence_number=1000) THROW 51111, ''Forced local smoke-test failure.'', 1;
END');
BEGIN TRY
    EXEC dwh.usp_load_facts @rollback;
    THROW 51112, 'Expected rollback failure was not propagated.', 1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER() <> 51111 THROW;
END CATCH;
DROP TRIGGER dwh.tr_smoke_rollback;
IF EXISTS (SELECT 1 FROM dwh.fact_traffic WHERE batch_id=@rollback)
   OR EXISTS (SELECT 1 FROM staging.rejected_event WHERE batch_id=@rollback)
   OR EXISTS (SELECT 1 FROM dwh.dim_date WHERE date_key='2026-11-28')
   OR EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id=@rollback AND completed_at_utc IS NOT NULL)
    THROW 51113, 'Failed load left partial changes.', 1;
EXEC dwh.usp_load_facts @rollback;
IF NOT EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id=@rollback AND inserted_rows=1 AND rejected_rows=1)
    THROW 51114, 'Retry after transactional failure did not recover.', 1;

PRINT 'PASS: all 3 hubs, file reopen, rerun, late arrival, rejected values, demo exclusion, dimensions, and failure rollback/retry.';
GO
