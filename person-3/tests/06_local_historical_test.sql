-- Synthetic fixtures for an empty disposable local database only.
SET NOCOUNT ON;
IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%'
    THROW 51300, 'Use a disposable traffic_p3_test_<suffix> database.', 1;
DECLARE @traffic uniqueidentifier = NEWID(), @weather uniqueidentifier = NEWID();
DECLARE @hour datetime2 = DATEADD(HOUR, DATEDIFF(HOUR, 0, SYSUTCDATETIME()) - 2, 0);
INSERT staging.load_batch(batch_id,hub_name,capture_file,file_key) VALUES
(@traffic,'traffic_events',N'local/history/traffic.avro',HASHBYTES('SHA2_256',N'local/history/traffic.avro')),
(@weather,'weather_events',N'local/history/weather.avro',HASHBYTES('SHA2_256',N'local/history/weather.avro'));

INSERT staging.traffic(batch_id,namespace_name,partition_id,sequence_number,event_time,corridor_id,city,
                       current_speed_kmh,free_flow_speed_kmh,current_travel_time_sec,free_flow_travel_time_sec)
SELECT @traffic,'history',0,seq,CONVERT(varchar(33),event_utc,126)+'Z',corridor,city,speed,70,travel,100
FROM (VALUES
    (1,DATEADD(MINUTE,1,@hour),'ring_road','Cairo',20,200),
    (2,DATEADD(MINUTE,2,@hour),'ring_road','Cairo',40,150),
    (3,DATEADD(DAY,-8,@hour),'ring_road','Cairo',60,100),
    (4,DATEADD(DAY,1,SYSUTCDATETIME()),'ring_road','Cairo',65,100),
    (5,DATEADD(MINUTE,1,@hour),'alexandria_corniche','Alexandria',30,100),
    (6,DATEADD(MINUTE,3,@hour),'ring_road','Cairo',0,500)
) records(seq,event_utc,corridor,city,speed,travel);
INSERT staging.weather(batch_id,namespace_name,partition_id,sequence_number,event_time,city,temperature_c,
                       wind_speed_kmh,precipitation_mm,weather_code)
SELECT @weather,'history',0,seq,CONVERT(varchar(33),event_utc,126)+'Z','Cairo',24,wind,rain,code
FROM (VALUES (1,@hour,45,0,0),(2,DATEADD(MINUTE,10,@hour),10,1,61))
    records(seq,event_utc,wind,rain,code);
EXEC staging.usp_seal_file @traffic;
EXEC staging.usp_seal_file @weather;
EXEC dwh.usp_load_facts @traffic;
EXEC dwh.usp_load_facts @weather;

-- A demo window recorded after loading must still be respected by the views.
INSERT staging.demo_window(corridor_id,start_utc,end_utc)
VALUES ('ring_road',DATEADD(MINUTE,3,@hour),DATEADD(MINUTE,4,@hour));

SET DATEFIRST 1;
IF (SELECT COUNT(*) FROM dbo.v_historical_baselines) <> 2
    THROW 51301, 'The rolling baseline included an expired, future or demo row.', 1;
IF NOT EXISTS (
    SELECT 1 FROM dbo.v_historical_baselines
    WHERE corridor_id='ring_road' AND baseline_speed_kmh=30 AND baseline_congestion_index=.75
      AND hour_utc=DATEPART(HOUR,@hour)
      AND day_of_week=((DATEDIFF(DAY,CONVERT(date,'19000107',112),@hour)%7+7)%7)+1
)
    THROW 51302, 'Baseline averages or UTC calendar mismatch.', 1;
SET DATEFIRST 7;
IF NOT EXISTS (SELECT 1 FROM dbo.v_historical_baselines WHERE corridor_id='ring_road' AND baseline_speed_kmh=30)
    THROW 51303, 'The weekday setting changed the baseline.', 1;
IF (SELECT COUNT(*) FROM dbo.v_weather_traffic_impact) <> 1
    THROW 51304, 'Unmatched city/hour observations were included in the weather comparison.', 1;
IF NOT EXISTS (
    SELECT 1 FROM dbo.v_weather_traffic_impact
    WHERE city='Cairo' AND weather_condition='Rain' AND sample_count=2
      AND avg_speed_kmh=30 AND avg_congestion_index=.75
)
    THROW 51305, 'Multiple weather reports multiplied traffic rows or changed averages.', 1;

DECLARE @baseline nvarchar(max), @impact nvarchar(max);
SELECT @baseline=STRING_AGG(name,',') WITHIN GROUP (ORDER BY column_id)
FROM sys.columns WHERE object_id=OBJECT_ID('dbo.v_historical_baselines');
SELECT @impact=STRING_AGG(name,',') WITHIN GROUP (ORDER BY column_id)
FROM sys.columns WHERE object_id=OBJECT_ID('dbo.v_weather_traffic_impact');
IF @baseline <> 'corridor_id,display_name,day_of_week,hour_utc,baseline_speed_kmh,baseline_congestion_index'
   OR @impact <> 'city,weather_condition,avg_speed_kmh,avg_congestion_index,sample_count'
    THROW 51306, 'Published dashboard column contract mismatch.', 1;
PRINT 'PASS: DWH historical columns, rolling seven days, UTC calendar, demo exclusion, unmatched weather, and weather join cardinality.';
GO
