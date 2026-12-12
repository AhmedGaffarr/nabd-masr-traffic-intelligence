-- Compatibility install: apply DWH schema first (staging.demo_window required).
-- Historical DWH definitions are preserved when this script is rerun.
CREATE OR ALTER VIEW dbo.v_latest_corridor_status
AS
WITH ranked AS (
    SELECT corridor_id, city, window_end, avg_speed_kmh, free_flow_speed_kmh,
           congestion_index, status_label,
           ROW_NUMBER() OVER (
               PARTITION BY corridor_id
               ORDER BY window_end DESC, congestion_index DESC, avg_speed_kmh ASC,
                        free_flow_speed_kmh DESC, status_label, city
           ) AS row_num
    FROM dbo.live_traffic_status t
    WHERE t.window_end <= DATEADD(SECOND,30,SYSUTCDATETIME())
      AND NOT EXISTS (SELECT 1 FROM staging.demo_window w WHERE w.corridor_id=t.corridor_id
                      AND t.window_end>=w.start_utc AND t.window_end<w.end_utc)
)
SELECT t.corridor_id, c.display_name, t.city, c.lat, c.lon, t.window_end,
       t.avg_speed_kmh, t.free_flow_speed_kmh, t.congestion_index, t.status_label
FROM ranked AS t
JOIN dbo.dim_corridors AS c ON c.corridor_id = t.corridor_id
WHERE t.row_num = 1;
GO

CREATE OR ALTER VIEW dbo.v_latest_vehicles
AS
WITH ranked AS (
    SELECT vehicle_id, corridor_id, lat, lon, speed_kmh, heading_deg, event_time,
           ROW_NUMBER() OVER (
               PARTITION BY vehicle_id
               ORDER BY event_time DESC, corridor_id, lat, lon, speed_kmh, heading_deg
           ) AS row_num
    FROM dbo.live_vehicles v
    WHERE event_time >= DATEADD(MINUTE, -2, SYSUTCDATETIME())
      AND event_time <= DATEADD(SECOND,30,SYSUTCDATETIME())
      AND NOT EXISTS (SELECT 1 FROM staging.demo_window w WHERE w.corridor_id=v.corridor_id
                      AND v.event_time>=w.start_utc AND v.event_time<w.end_utc)
)
SELECT vehicle_id, corridor_id, lat, lon, speed_kmh, heading_deg, event_time
FROM ranked
WHERE row_num = 1;
GO

CREATE OR ALTER VIEW dbo.v_traffic_trends_2h
AS
SELECT t.window_end, t.corridor_id, c.display_name, t.city,
       t.avg_speed_kmh, t.congestion_index
FROM dbo.live_traffic_status AS t
JOIN dbo.dim_corridors AS c ON c.corridor_id = t.corridor_id
WHERE t.window_end >= DATEADD(HOUR, -2, SYSUTCDATETIME())
  AND t.window_end <= DATEADD(SECOND,30,SYSUTCDATETIME())
  AND NOT EXISTS (SELECT 1 FROM staging.demo_window w WHERE w.corridor_id=t.corridor_id
                  AND t.window_end>=w.start_utc AND t.window_end<w.end_utc);
GO
-- Preserve the DWH cutover if this compatibility script is rerun.
IF NOT EXISTS (SELECT 1 FROM sys.sql_expression_dependencies
               WHERE referencing_id=OBJECT_ID(N'dbo.v_historical_baselines') AND referenced_schema_name=N'dwh')
    EXEC(N'CREATE OR ALTER VIEW dbo.v_historical_baselines
AS
WITH traffic AS (
    SELECT corridor_id, avg_speed_kmh, congestion_index,
           -- Sunday = 1, independent of the caller''s SET DATEFIRST.
           ((DATEDIFF(DAY, CONVERT(date, ''19000107'', 112), window_end) % 7 + 7) % 7) + 1 AS day_of_week,
           DATEPART(HOUR, window_end) AS hour_utc
    FROM dbo.live_traffic_status src
    WHERE window_end >= DATEADD(DAY, -7, SYSUTCDATETIME())
      AND window_end <= DATEADD(SECOND,30,SYSUTCDATETIME())
      AND NOT EXISTS (SELECT 1 FROM staging.demo_window w WHERE w.corridor_id=src.corridor_id
                      AND src.window_end>=w.start_utc AND src.window_end<w.end_utc)
)
SELECT t.corridor_id, c.display_name, t.day_of_week, t.hour_utc,
       AVG(t.avg_speed_kmh) AS baseline_speed_kmh,
       AVG(t.congestion_index) AS baseline_congestion_index
FROM traffic AS t
JOIN dbo.dim_corridors AS c ON c.corridor_id = t.corridor_id
GROUP BY t.corridor_id, c.display_name, t.day_of_week, t.hour_utc;');
ELSE PRINT 'Keeping existing DWH definition of dbo.v_historical_baselines';
GO
-- Preserve the DWH cutover if this compatibility script is rerun.
IF NOT EXISTS (SELECT 1 FROM sys.sql_expression_dependencies
               WHERE referencing_id=OBJECT_ID(N'dbo.v_weather_traffic_impact') AND referenced_schema_name=N'dwh')
    EXEC(N'CREATE OR ALTER VIEW dbo.v_weather_traffic_impact
AS
WITH weather_samples AS (
    SELECT city, DATEADD(HOUR, DATEDIFF(HOUR, 0, event_time), 0) AS hour_start,
           CASE
               WHEN precipitation_mm > 0 OR weather_code IN
                    (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99) THEN 3
               WHEN wind_speed_kmh >= 30 THEN 2
               WHEN weather_code IN (0, 1) THEN 0
               ELSE 1
           END AS condition_rank
    FROM dbo.live_weather
    WHERE event_time <= DATEADD(SECOND,30,SYSUTCDATETIME())
),
weather_hours AS (
    SELECT city, hour_start,
           CASE MAX(condition_rank)
               WHEN 3 THEN ''Rain''
               WHEN 2 THEN ''Wind''
               WHEN 0 THEN ''Clear''
               ELSE ''Other''
           END AS weather_condition
    FROM weather_samples
    GROUP BY city, hour_start
)
SELECT t.city, w.weather_condition,
       AVG(t.avg_speed_kmh) AS avg_speed_kmh,
       AVG(t.congestion_index) AS avg_congestion_index,
       COUNT_BIG(*) AS sample_count
FROM dbo.live_traffic_status AS t
JOIN weather_hours AS w ON w.city = t.city
   AND t.window_end >= w.hour_start
   AND t.window_end < DATEADD(HOUR, 1, w.hour_start)
WHERE t.window_end <= DATEADD(SECOND,30,SYSUTCDATETIME())
  AND NOT EXISTS (SELECT 1 FROM staging.demo_window x WHERE x.corridor_id=t.corridor_id
                  AND t.window_end>=x.start_utc AND t.window_end<x.end_utc)
GROUP BY t.city, w.weather_condition;');
ELSE PRINT 'Keeping existing DWH definition of dbo.v_weather_traffic_impact';
GO
