-- Separate cutover after the first successful warehouse load and coverage review.
-- Local fixture databases may install the views before creating their test data.
SET XACT_ABORT ON;
IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%'
   AND (NOT EXISTS (SELECT 1 FROM dwh.fact_traffic) OR NOT EXISTS (SELECT 1 FROM dwh.fact_weather))
    THROW 51024, 'Load and validate traffic and weather facts before historical cutover.', 1;
IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%'
   AND NOT EXISTS (
       SELECT 1 FROM dwh.fact_traffic f
       JOIN dwh.dim_corridor c ON c.corridor_key=f.corridor_key
       WHERE f.event_utc>=DATEADD(DAY,-7,SYSUTCDATETIME())
         AND f.event_utc<=DATEADD(SECOND,30,SYSUTCDATETIME())
         AND NOT EXISTS (SELECT 1 FROM staging.demo_window w
             WHERE w.corridor_id=c.corridor_id AND f.event_utc>=w.start_utc AND f.event_utc<w.end_utc)
   )
    THROW 51029, 'No eligible traffic facts in the rolling baseline period.', 1;
IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%'
   AND NOT EXISTS (
       SELECT 1 FROM dwh.fact_traffic f
       JOIN dwh.dim_corridor c ON c.corridor_key=f.corridor_key
       JOIN dwh.fact_weather w ON w.city=c.city
         AND f.event_utc>=DATEADD(HOUR,DATEDIFF(HOUR,0,w.event_utc),0)
         AND f.event_utc<DATEADD(HOUR,DATEDIFF(HOUR,0,w.event_utc)+1,0)
       WHERE f.event_utc<=DATEADD(SECOND,30,SYSUTCDATETIME())
         AND w.event_utc<=DATEADD(SECOND,30,SYSUTCDATETIME())
         AND NOT EXISTS (SELECT 1 FROM staging.demo_window x
             WHERE x.corridor_id=c.corridor_id AND f.event_utc>=x.start_utc AND f.event_utc<x.end_utc)
   )
    THROW 51030, 'No eligible city/hour traffic-weather match; review warehouse coverage before cutover.', 1;
BEGIN TRY
    BEGIN TRANSACTION;
    EXEC(N'CREATE OR ALTER VIEW dbo.v_historical_baselines
AS
SELECT c.corridor_id, c.display_name, CONVERT(int, d.day_of_week) AS day_of_week,
       CONVERT(int, t.hour_utc) AS hour_utc,
       AVG(f.current_speed_kmh) AS baseline_speed_kmh,
       AVG(f.congestion_index) AS baseline_congestion_index
FROM dwh.fact_traffic f
JOIN dwh.dim_corridor c ON c.corridor_key = f.corridor_key
JOIN dwh.dim_date d ON d.date_key = f.date_key
JOIN dwh.dim_time t ON t.time_key = f.time_key
WHERE f.event_utc >= DATEADD(DAY, -7, SYSUTCDATETIME())
  AND f.event_utc <= DATEADD(SECOND,30,SYSUTCDATETIME())
  AND NOT EXISTS (
      SELECT 1 FROM staging.demo_window w
      WHERE w.corridor_id = c.corridor_id
        AND f.event_utc >= w.start_utc AND f.event_utc < w.end_utc
  )
GROUP BY c.corridor_id, c.display_name, d.day_of_week, t.hour_utc;');
    EXEC(N'CREATE OR ALTER VIEW dbo.v_weather_traffic_impact
AS
WITH weather_samples AS (
    SELECT city, DATEADD(HOUR, DATEDIFF(HOUR, 0, event_utc), 0) AS hour_start,
           CASE
               WHEN precipitation_mm > 0 OR weather_code IN
                    (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99) THEN 3
               WHEN wind_speed_kmh >= 30 THEN 2
               WHEN weather_code IN (0, 1) THEN 0
               ELSE 1
           END AS condition_rank
    FROM dwh.fact_weather
    WHERE event_utc <= DATEADD(SECOND,30,SYSUTCDATETIME())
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
SELECT c.city, w.weather_condition,
       AVG(f.current_speed_kmh) AS avg_speed_kmh,
       AVG(f.congestion_index) AS avg_congestion_index,
       COUNT_BIG(*) AS sample_count
FROM dwh.fact_traffic f
JOIN dwh.dim_corridor c ON c.corridor_key = f.corridor_key
JOIN weather_hours w ON w.city = c.city
    AND f.event_utc >= w.hour_start
    AND f.event_utc < DATEADD(HOUR, 1, w.hour_start)
WHERE f.event_utc <= DATEADD(SECOND,30,SYSUTCDATETIME())
  AND NOT EXISTS (
      SELECT 1 FROM staging.demo_window x
      WHERE x.corridor_id = c.corridor_id
        AND f.event_utc >= x.start_utc AND f.event_utc < x.end_utc
  )
GROUP BY c.city, w.weather_condition;');
    COMMIT;
END TRY
BEGIN CATCH
    IF XACT_STATE()<>0 ROLLBACK;
    THROW;
END CATCH;
GO
