-- Disposable local database only. Install 01/08/02/03/10 and the live views first.
SET NOCOUNT ON;
IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%'
    THROW 51115,'Disposable local database only.',1;

DECLARE @paths TABLE(path nvarchar(1024));
INSERT @paths VALUES
(N'/raw/ns/traffic_events/0/2026/12/10/23/28/41.avro'),
(N'//raw/ns/traffic_events/0/2026/12/10/23/28/41.avro'),
(N'abfss://trafficdata@adlstrafficintelligence.dfs.core.windows.net//raw/ns/traffic_events/0/2026/12/10/23/28/41.avro'),
(N'https://adlstrafficintelligence.blob.core.windows.net/trafficdata//raw/ns/traffic_events/0/2026/12/10/23/28/41.avro'),
(N'raw/ns/traffic_events//0/2026/12/10/23/28/41.avro'),
(N'raw\ns\traffic_events\0\2026\12\10\23\28\41.avro');
DECLARE @path nvarchar(1024);
DECLARE bad_paths CURSOR LOCAL FAST_FORWARD FOR SELECT path FROM @paths;
OPEN bad_paths;
FETCH NEXT FROM bad_paths INTO @path;
WHILE @@FETCH_STATUS=0
BEGIN
    BEGIN TRY
        EXEC staging.usp_begin_file 'weather_events',@path;
        THROW 51130,'Ambiguous path accepted.',1;
    END TRY
    BEGIN CATCH
        IF ERROR_NUMBER()<>51018 THROW;
    END CATCH;
    FETCH NEXT FROM bad_paths INTO @path;
END;
CLOSE bad_paths;
DEALLOCATE bad_paths;
IF EXISTS (SELECT 1 FROM staging.load_batch) THROW 51131,'Rejected paths left registrations.',1;
BEGIN TRY
    EXEC staging.usp_begin_file 'weather_events',N'raw/ns/traffic_events/0/2026/12/10/23/28/41.avro';
    THROW 51132,'Hub mismatch accepted.',1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER()<>51019 THROW;
END CATCH;

-- No demo exclusion can be registered without the explicit display-finished flag.
DECLARE @events_start datetime2(7)='2026-12-10T23:28:41.1234567',
        @events_end datetime2(7)='2026-12-10T23:28:59.9000000';
BEGIN TRY
    EXEC staging.usp_record_demo 'ring_road',@events_start,@events_end;
    THROW 51133,'Demo recorded before display-finished acknowledgement.',1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER()<>51025 THROW;
END CATCH;
IF EXISTS (SELECT 1 FROM staging.demo_window) THROW 51134,'Premature exclusion created.',1;

INSERT dbo.live_traffic_status VALUES
('2026-12-10T23:28:00','ring_road','Cairo',40,70,200,150,.333,'Moderate'),
('2026-12-10T23:29:00','ring_road','Cairo',0,70,15000,150,99,'Gridlock');
IF NOT EXISTS (SELECT 1 FROM dbo.v_latest_corridor_status WHERE corridor_id='ring_road' AND congestion_index=99)
    THROW 51135,'Jam hidden before exclusion was registered.',1;
EXEC staging.usp_record_demo 'ring_road',@events_start,@events_end,1;
EXEC staging.usp_record_demo 'ring_road',@events_start,@events_end,1;
IF (SELECT COUNT(*) FROM staging.demo_window)<>1
   OR NOT EXISTS (SELECT 1 FROM staging.demo_window WHERE start_utc=@events_start AND end_utc='2026-12-10T23:30:00')
    THROW 51136,'Demo padding or idempotency failed.',1;
IF EXISTS (SELECT 1 FROM dbo.v_latest_corridor_status WHERE congestion_index=99)
    THROW 51137,'ASA rounded window label not excluded.',1;
-- Midnight rollover and exact minute-boundary end both leave the rounded label inside.
EXEC staging.usp_record_demo 'october_bridge','2026-12-10T23:59:58','2026-12-10T23:59:59.9',1;
EXEC staging.usp_record_demo 'salah_salem','2026-12-10T22:28:00','2026-12-10T22:28:00',1;
IF NOT EXISTS (SELECT 1 FROM staging.demo_window WHERE corridor_id='october_bridge' AND end_utc='2026-12-11T00:01:00')
   OR NOT EXISTS (SELECT 1 FROM staging.demo_window WHERE corridor_id='salah_salem' AND end_utc='2026-12-10T22:30:00')
    THROW 51138,'Demo minute-boundary padding failed.',1;

-- Same identity with conflicting valid payloads must retain the FIRST raw row.
DECLARE @t uniqueidentifier=NEWID(),@w uniqueidentifier=NEWID(),@v uniqueidentifier=NEWID();
INSERT staging.load_batch(batch_id,hub_name,capture_file,file_key)
SELECT bid,hub,path,HASHBYTES('SHA2_256',path) FROM (VALUES
(@t,'traffic_events',N'local/minor/traffic'),(@w,'weather_events',N'local/minor/weather'),
(@v,'vehicle_position_events',N'local/minor/vehicles')) f(bid,hub,path);
INSERT staging.capture_raw(batch_id,namespace_name,partition_id,sequence_number,body)
SELECT @t,'order',0,1,CONVERT(varbinary(max),json_body) FROM (VALUES
(1,'{"event_time":"2026-12-10T20:00:00Z","corridor_id":"ring_road","city":"Cairo","current_speed_kmh":31,"free_flow_speed_kmh":70,"current_travel_time_sec":200,"free_flow_travel_time_sec":150}'),
(2,'{"event_time":"2026-12-10T20:00:00Z","corridor_id":"ring_road","city":"Cairo","current_speed_kmh":62,"free_flow_speed_kmh":70,"current_travel_time_sec":200,"free_flow_travel_time_sec":150}')
) p(n,json_body) ORDER BY n;
INSERT staging.capture_raw(batch_id,namespace_name,partition_id,sequence_number,body)
SELECT @w,'order',0,1,CONVERT(varbinary(max),json_body) FROM (VALUES
(1,'{"event_time":"2026-12-10T20:00:00Z","city":"Cairo","temperature_c":21,"wind_speed_kmh":10,"precipitation_mm":0,"weather_code":1}'),
(2,'{"event_time":"2026-12-10T20:00:00Z","city":"Cairo","temperature_c":29,"wind_speed_kmh":10,"precipitation_mm":0,"weather_code":1}')
) p(n,json_body) ORDER BY n;
INSERT staging.capture_raw(batch_id,namespace_name,partition_id,sequence_number,body)
SELECT @v,'order',0,1,CONVERT(varbinary(max),json_body) FROM (VALUES
(1,'{"event_time":"2026-12-10T20:00:00Z","vehicle_id":"BUS_01","corridor_id":"ring_road","lat":30,"lon":31,"speed_kmh":40,"heading_deg":92}'),
(2,'{"event_time":"2026-12-10T20:00:00Z","vehicle_id":"BUS_01","corridor_id":"ring_road","lat":30,"lon":31,"speed_kmh":40,"heading_deg":180}')
) p(n,json_body) ORDER BY n;
EXEC staging.usp_seal_file @t;
EXEC staging.usp_seal_file @w;
EXEC staging.usp_seal_file @v;
EXEC dwh.usp_load_facts @t;
EXEC dwh.usp_load_facts @w;
EXEC dwh.usp_load_facts @v;
IF NOT EXISTS (SELECT 1 FROM dwh.fact_traffic WHERE current_speed_kmh=31)
   OR NOT EXISTS (SELECT 1 FROM dwh.fact_weather WHERE temperature_c=21)
   OR NOT EXISTS (SELECT 1 FROM dwh.fact_vehicle_positions WHERE heading_deg=92)
   OR EXISTS (SELECT 1 FROM staging.load_batch WHERE inserted_rows<>1 OR duplicate_rows<>1)
    THROW 51139,'First raw row did not win deterministically.',1;
-- The same demo is excluded from raw historical loading after the live display.
DECLARE @jam uniqueidentifier=NEWID();
INSERT staging.load_batch(batch_id,hub_name,capture_file,file_key)
VALUES (@jam,'traffic_events',N'local/minor/jam',HASHBYTES('SHA2_256',N'local/minor/jam'));
INSERT staging.capture_raw(batch_id,namespace_name,partition_id,sequence_number,body)
VALUES (@jam,'jam',0,1,CONVERT(varbinary(max),'{"event_time":"2026-12-10T23:28:41.1234567Z","corridor_id":"ring_road","city":"Cairo","current_speed_kmh":0,"free_flow_speed_kmh":70,"current_travel_time_sec":15000,"free_flow_travel_time_sec":150}'));
EXEC staging.usp_seal_file @jam;
EXEC dwh.usp_load_facts @jam;
IF NOT EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id=@jam AND inserted_rows=0 AND excluded_rows=1)
    THROW 51140,'Displayed demo leaked into historical facts.',1;
PRINT 'Three minor findings regressions PASS';
