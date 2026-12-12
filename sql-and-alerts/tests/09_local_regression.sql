-- Disposable local database ONLY. Run after 01,08,02,03 and live view DDL.
SET NOCOUNT ON;
IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%'
    THROW 51115, 'Use a disposable traffic_p3_test_<suffix> database.', 1;

-- The same storage object in all documented URI forms reuses one registration.
EXEC staging.usp_begin_file 'traffic_events',N'raw/evhns-traffic-intelligence/traffic_events/0/2026/12/10/23/28/41.avro';
EXEC staging.usp_begin_file 'traffic_events',N' https://adlstrafficintelligence.blob.core.windows.net/trafficdata/raw/evhns-traffic-intelligence/traffic_events/0/2026/12/10/23/28/41.avro ';
EXEC staging.usp_begin_file 'traffic_events',N'abfss://trafficdata@adlstrafficintelligence.dfs.core.windows.net/raw/evhns-traffic-intelligence/traffic_events/0/2026/12/10/23/28/41.avro';
IF (SELECT COUNT(*) FROM staging.load_batch)<>1 THROW 51120, 'URI normalization failed.',1;

DECLARE @t uniqueidentifier=(SELECT TOP (1) batch_id FROM staging.load_batch),
        @v uniqueidentifier=NEWID(),@w uniqueidentifier=NEWID();
INSERT staging.load_batch(batch_id,hub_name,capture_file,file_key)
VALUES (@v,'vehicle_position_events',N'local/regression/gps',HASHBYTES('SHA2_256',N'local/regression/gps')),
       (@w,'weather_events',N'local/regression/weather',HASHBYTES('SHA2_256',N'local/regression/weather'));
INSERT staging.demo_window(corridor_id,start_utc,end_utc,reason)
VALUES ('ring_road','2026-12-10T23:00:00','2026-12-10T23:01:00',N'Local replay regression');

-- Replayed valid, invalid and demo identities must count once each.
INSERT staging.traffic(batch_id,namespace_name,partition_id,sequence_number,event_time,corridor_id,city,
    current_speed_kmh,free_flow_speed_kmh,current_travel_time_sec,free_flow_travel_time_sec)
SELECT @t,'replay',0,n.seq,n.ts,'ring_road','Cairo',n.speed,70,400,n.free_time
FROM (VALUES (1,' 2026-12-10T22:59:00Z ',30,150),(2,'2026-12-10T22:59:00Z',30,0),
             (3,'2026-12-10T23:00:30Z',0,150)) n(seq,ts,speed,free_time)
CROSS JOIN (VALUES (1),(2)) attempts(n);
EXEC staging.usp_seal_file @t;
EXEC dwh.usp_load_facts @t;
IF NOT EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id=@t
               AND inserted_rows=1 AND rejected_rows=1 AND excluded_rows=1 AND duplicate_rows=3)
    THROW 51121,'Replay counts include duplicate rejects or demo rows.',1;

INSERT staging.vehicles(batch_id,namespace_name,partition_id,sequence_number,event_time,
                       vehicle_id,corridor_id,lat,lon,speed_kmh,heading_deg)
VALUES (@v,'regression',0,1,' 2026-12-10T22:59:00Z ','BUS_01','ring_road',29,32,160,'360.0'),
       (@v,'regression',0,2,'2026-12-10T22:59:00Z','BUS_02','ring_road',0,0,250,'90'),
       (@v,'regression',0,3,'2026-12-10T22:59:00Z','BUS_03','ring_road',30,31,40,'92.5');
EXEC staging.usp_seal_file @v;
EXEC dwh.usp_load_facts @v;
IF NOT EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id=@v AND inserted_rows=1 AND rejected_rows=2)
    THROW 51122,'Vehicle quality boundaries failed.',1;
INSERT staging.weather(batch_id,namespace_name,partition_id,sequence_number,event_time,city,
                      temperature_c,wind_speed_kmh,precipitation_mm,weather_code)
VALUES (@w,'regression',0,1,' 2026-12-10T22:59:00Z ','Cairo',20,10,0,'1.0'),
       (@w,'regression',0,2,'2026-12-10T22:59:00Z','Cairo',20,10,0,'1.5');
EXEC staging.usp_seal_file @w;
EXEC dwh.usp_load_facts @w;
IF NOT EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id=@w AND inserted_rows=1 AND rejected_rows=1)
    THROW 51123,'Integral decimal normalization failed.',1;
IF EXISTS (SELECT 1 FROM dwh.dim_time WHERE time_key=23*3600+30)
    THROW 51124,'Demo-only times leaked into dimensions.',1;

-- Bad UTF-8 inside otherwise valid JSON rolls back decode and sealing.
DECLARE @bad uniqueidentifier=NEWID();
INSERT staging.load_batch(batch_id,hub_name,capture_file,file_key)
VALUES (@bad,'traffic_events',N'local/bad-utf8',HASHBYTES('SHA2_256',N'local/bad-utf8'));
INSERT staging.capture_raw(batch_id,namespace_name,partition_id,sequence_number,body)
VALUES (@bad,'regression',0,1,0x7B2278223A22FF227D);
BEGIN TRY
    EXEC staging.usp_seal_file @bad;
    THROW 51125,'Invalid UTF-8 accepted.',1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER()<>51022 THROW;
END CATCH;
IF EXISTS (SELECT 1 FROM staging.load_batch WHERE batch_id=@bad AND sealed_at_utc IS NOT NULL)
   OR EXISTS (SELECT 1 FROM staging.traffic WHERE batch_id=@bad)
    THROW 51126,'Decode failure did not roll back.',1;

-- All live traffic views exclude demo intervals; small producer clock skew is tolerated.
DECLARE @now datetime2(7)=SYSUTCDATETIME();
INSERT staging.demo_window(corridor_id,start_utc,end_utc)
VALUES ('ring_road',DATEADD(MINUTE,-15,@now),DATEADD(MINUTE,-5,@now));
INSERT dbo.live_traffic_status VALUES
(DATEADD(MINUTE,-20,@now),'ring_road','Cairo',30,70,300,150,1,'Heavy'),
(DATEADD(MINUTE,-10,@now),'ring_road','Cairo',0,70,15000,150,99,'Gridlock'),
(DATEADD(SECOND,15,@now),'october_bridge','Cairo',25,70,300,150,1,'Heavy'),
(DATEADD(DAY,1,@now),'alexandria_corniche','Alexandria',25,70,300,150,1,'Heavy');
INSERT dbo.live_vehicles VALUES
(DATEADD(SECOND,15,@now),'BUS_01','october_bridge',30,31,40,92);
IF (SELECT COUNT(*) FROM dbo.v_latest_corridor_status)<>2
   OR EXISTS (SELECT 1 FROM dbo.v_latest_corridor_status WHERE congestion_index=99)
   OR EXISTS (SELECT 1 FROM dbo.v_historical_baselines WHERE baseline_congestion_index=99)
   OR (SELECT COUNT(*) FROM dbo.v_traffic_trends_2h)<>2
   OR (SELECT COUNT(*) FROM dbo.v_latest_vehicles)<>1
    THROW 51127,'Live demo filters or clock tolerance failed.',1;
PRINT 'Review regressions PASS';
