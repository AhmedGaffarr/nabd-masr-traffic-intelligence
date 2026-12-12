CREATE OR ALTER VIEW staging.v_traffic_validated
AS
WITH parsed AS (
    SELECT stage_id, batch_id, NULLIF(LTRIM(RTRIM(namespace_name)), '') AS namespace_name,
           partition_id, sequence_number,
           CASE WHEN RIGHT(LTRIM(RTRIM(event_time)) COLLATE Latin1_General_100_BIN2, 1) = 'Z'
                     AND CHARINDEX('T', LTRIM(RTRIM(event_time)) COLLATE Latin1_General_100_BIN2) = 11
                THEN CONVERT(datetime2(7), TRY_CONVERT(datetimeoffset(7), LTRIM(RTRIM(event_time)), 127)) END AS event_utc,
           CASE WHEN LEN(LTRIM(RTRIM(corridor_id))) <= 50 THEN NULLIF(LTRIM(RTRIM(corridor_id)), '') END AS corridor_id,
           CASE WHEN LEN(LTRIM(RTRIM(city))) <= 50 THEN NULLIF(LTRIM(RTRIM(city)), '') END AS city,
           TRY_CONVERT(float, NULLIF(LTRIM(RTRIM(current_speed_kmh)), '')) AS current_speed_kmh,
           TRY_CONVERT(float, NULLIF(LTRIM(RTRIM(free_flow_speed_kmh)), '')) AS free_flow_speed_kmh,
           TRY_CONVERT(float, NULLIF(LTRIM(RTRIM(current_travel_time_sec)), '')) AS current_travel_time_sec,
           TRY_CONVERT(float, NULLIF(LTRIM(RTRIM(free_flow_travel_time_sec)), '')) AS free_flow_travel_time_sec
    FROM staging.traffic
)
SELECT p.*,
       CASE
           WHEN namespace_name IS NULL OR partition_id IS NULL OR partition_id < 0
                OR sequence_number IS NULL OR sequence_number < 0 THEN 'invalid source identity'
           WHEN event_utc IS NULL THEN 'invalid UTC event_time'
           WHEN corridor_id IS NULL OR city IS NULL THEN 'missing corridor or city'
           WHEN NOT EXISTS (SELECT 1 FROM dbo.dim_corridors c WHERE c.corridor_id = p.corridor_id AND c.city = p.city) THEN 'unknown corridor or city mismatch'
           WHEN current_speed_kmh IS NULL OR current_speed_kmh < 0 OR free_flow_speed_kmh IS NULL OR free_flow_speed_kmh <= 0 THEN 'invalid speed'
           WHEN current_travel_time_sec IS NULL OR current_travel_time_sec <= 0 OR free_flow_travel_time_sec IS NULL OR free_flow_travel_time_sec <= 0 THEN 'invalid travel time'
       END AS rejection_reason
FROM parsed p;
GO

CREATE OR ALTER VIEW staging.v_weather_validated
AS
WITH parsed AS (
    SELECT stage_id, batch_id, NULLIF(LTRIM(RTRIM(namespace_name)), '') AS namespace_name,
           partition_id, sequence_number,
           CASE WHEN RIGHT(LTRIM(RTRIM(event_time)) COLLATE Latin1_General_100_BIN2, 1) = 'Z'
                     AND CHARINDEX('T', LTRIM(RTRIM(event_time)) COLLATE Latin1_General_100_BIN2) = 11
                THEN CONVERT(datetime2(7), TRY_CONVERT(datetimeoffset(7), LTRIM(RTRIM(event_time)), 127)) END AS event_utc,
           CASE WHEN LEN(LTRIM(RTRIM(city))) <= 50 THEN NULLIF(LTRIM(RTRIM(city)), '') END AS city,
           TRY_CONVERT(float, NULLIF(LTRIM(RTRIM(temperature_c)), '')) AS temperature_c,
           TRY_CONVERT(float, NULLIF(LTRIM(RTRIM(wind_speed_kmh)), '')) AS wind_speed_kmh,
           TRY_CONVERT(float, NULLIF(LTRIM(RTRIM(precipitation_mm)), '')) AS precipitation_mm,
           CASE WHEN TRY_CONVERT(decimal(38,18), NULLIF(LTRIM(RTRIM(weather_code)), '')) = FLOOR(TRY_CONVERT(decimal(38,18), NULLIF(LTRIM(RTRIM(weather_code)), ''))) THEN TRY_CONVERT(int, TRY_CONVERT(decimal(38,18), NULLIF(LTRIM(RTRIM(weather_code)), ''))) END AS weather_code
    FROM staging.weather
)
SELECT p.*,
       CASE
           WHEN namespace_name IS NULL OR partition_id IS NULL OR partition_id < 0
                OR sequence_number IS NULL OR sequence_number < 0 THEN 'invalid source identity'
           WHEN event_utc IS NULL THEN 'invalid UTC event_time'
           WHEN city IS NULL OR NOT EXISTS (SELECT 1 FROM dbo.dim_corridors c WHERE c.city = p.city) THEN 'unknown city'
           WHEN temperature_c IS NULL OR temperature_c NOT BETWEEN -10 AND 60 THEN 'invalid temperature'
           WHEN wind_speed_kmh IS NULL OR wind_speed_kmh < 0 OR precipitation_mm IS NULL OR precipitation_mm < 0 THEN 'invalid wind or precipitation'
           WHEN weather_code IS NULL OR weather_code NOT BETWEEN 0 AND 99 THEN 'invalid weather code'
       END AS rejection_reason
FROM parsed p;
GO

CREATE OR ALTER VIEW staging.v_vehicles_validated
AS
WITH parsed AS (
    SELECT stage_id, batch_id, NULLIF(LTRIM(RTRIM(namespace_name)), '') AS namespace_name,
           partition_id, sequence_number,
           CASE WHEN RIGHT(LTRIM(RTRIM(event_time)) COLLATE Latin1_General_100_BIN2, 1) = 'Z'
                     AND CHARINDEX('T', LTRIM(RTRIM(event_time)) COLLATE Latin1_General_100_BIN2) = 11
                THEN CONVERT(datetime2(7), TRY_CONVERT(datetimeoffset(7), LTRIM(RTRIM(event_time)), 127)) END AS event_utc,
           CASE WHEN LEN(LTRIM(RTRIM(vehicle_id))) <= 30 THEN NULLIF(LTRIM(RTRIM(vehicle_id)), '') END AS vehicle_id,
           CASE WHEN LEN(LTRIM(RTRIM(corridor_id))) <= 50 THEN NULLIF(LTRIM(RTRIM(corridor_id)), '') END AS corridor_id,
           TRY_CONVERT(float, NULLIF(LTRIM(RTRIM(lat)), '')) AS lat,
           TRY_CONVERT(float, NULLIF(LTRIM(RTRIM(lon)), '')) AS lon,
           TRY_CONVERT(float, NULLIF(LTRIM(RTRIM(speed_kmh)), '')) AS speed_kmh,
           CASE WHEN TRY_CONVERT(decimal(38,18), NULLIF(LTRIM(RTRIM(heading_deg)), '')) = FLOOR(TRY_CONVERT(decimal(38,18), NULLIF(LTRIM(RTRIM(heading_deg)), ''))) THEN TRY_CONVERT(int, TRY_CONVERT(decimal(38,18), NULLIF(LTRIM(RTRIM(heading_deg)), ''))) END AS heading_deg
    FROM staging.vehicles
)
SELECT p.*,
       CASE
           WHEN namespace_name IS NULL OR partition_id IS NULL OR partition_id < 0
                OR sequence_number IS NULL OR sequence_number < 0 THEN 'invalid source identity'
           WHEN event_utc IS NULL THEN 'invalid UTC event_time'
           WHEN vehicle_id IS NULL THEN 'missing vehicle'
           WHEN corridor_id IS NULL OR NOT EXISTS (SELECT 1 FROM dbo.dim_corridors c WHERE c.corridor_id = p.corridor_id) THEN 'unknown corridor'
           WHEN lat IS NULL OR lat NOT BETWEEN 29 AND 32 OR lon IS NULL OR lon NOT BETWEEN 29 AND 32 THEN 'invalid coordinates'
           WHEN speed_kmh IS NULL OR speed_kmh NOT BETWEEN 0 AND 160 OR heading_deg IS NULL OR heading_deg NOT BETWEEN 0 AND 360 THEN 'invalid speed or heading'
       END AS rejection_reason
FROM parsed p;
GO

-- The dimensions helper participates in the caller's transaction.
CREATE OR ALTER PROCEDURE dwh.usp_load_dimensions @batch_id uniqueidentifier
AS
BEGIN
    SET NOCOUNT ON;
    IF @@TRANCOUNT = 0 THROW 51010, 'Run the dimensions helper through dwh.usp_load_facts.', 1;

    INSERT dwh.dim_corridor(corridor_id, display_name, city, lat, lon)
    SELECT c.corridor_id, c.display_name, c.city, c.lat, c.lon
    FROM dbo.dim_corridors c
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_corridor d WHERE d.corridor_id = c.corridor_id);

    INSERT dwh.dim_vehicle_corridor(corridor_id,display_name,city,lat,lon)
    SELECT c.corridor_id,c.display_name,c.city,c.lat,c.lon FROM dbo.dim_corridors c
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_vehicle_corridor d WHERE d.corridor_id=c.corridor_id);
    INSERT dwh.dim_weather_city(city)
    SELECT DISTINCT c.city FROM dbo.dim_corridors c
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_weather_city d WHERE d.city=c.city);

    SELECT hub_name,event_utc INTO #dimension_times FROM (
        SELECT 'traffic' AS hub_name,event_utc FROM staging.v_traffic_validated v
        WHERE batch_id=@batch_id AND rejection_reason IS NULL
          AND NOT EXISTS (SELECT 1 FROM staging.demo_window w WHERE w.corridor_id=v.corridor_id
                          AND v.event_utc>=w.start_utc AND v.event_utc<w.end_utc)
        UNION ALL
        SELECT 'weather',event_utc FROM staging.v_weather_validated
        WHERE batch_id=@batch_id AND rejection_reason IS NULL
        UNION ALL
        SELECT 'vehicle',event_utc FROM staging.v_vehicles_validated v
        WHERE batch_id=@batch_id AND rejection_reason IS NULL
          AND NOT EXISTS (SELECT 1 FROM staging.demo_window w WHERE w.corridor_id=v.corridor_id
                          AND v.event_utc>=w.start_utc AND v.event_utc<w.end_utc)
    ) e;

    -- Traffic star owns these calendar rows.
    INSERT dwh.dim_date(date_key,day_of_week)
    SELECT t.date_key,((DATEDIFF(DAY,CONVERT(date,'19000107',112),t.date_key)%7+7)%7)+1
    FROM (SELECT DISTINCT CONVERT(date,event_utc) AS date_key FROM #dimension_times WHERE hub_name='traffic') t
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_date d WHERE d.date_key=t.date_key);
    INSERT dwh.dim_time(time_key,hour_utc)
    SELECT t.time_key,t.time_key/3600
    FROM (SELECT DISTINCT DATEDIFF(SECOND,CONVERT(date,event_utc),event_utc) AS time_key
          FROM #dimension_times WHERE hub_name='traffic') t
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_time d WHERE d.time_key=t.time_key);

    -- Weather star owns these calendar rows.
    INSERT dwh.dim_weather_date(date_key,day_of_week)
    SELECT t.date_key,((DATEDIFF(DAY,CONVERT(date,'19000107',112),t.date_key)%7+7)%7)+1
    FROM (SELECT DISTINCT CONVERT(date,event_utc) AS date_key FROM #dimension_times WHERE hub_name='weather') t
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_weather_date d WHERE d.date_key=t.date_key);
    INSERT dwh.dim_weather_time(time_key,hour_utc)
    SELECT t.time_key,t.time_key/3600
    FROM (SELECT DISTINCT DATEDIFF(SECOND,CONVERT(date,event_utc),event_utc) AS time_key
          FROM #dimension_times WHERE hub_name='weather') t
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_weather_time d WHERE d.time_key=t.time_key);

    -- Vehicle star owns these calendar rows.
    INSERT dwh.dim_vehicle_date(date_key,day_of_week)
    SELECT t.date_key,((DATEDIFF(DAY,CONVERT(date,'19000107',112),t.date_key)%7+7)%7)+1
    FROM (SELECT DISTINCT CONVERT(date,event_utc) AS date_key FROM #dimension_times WHERE hub_name='vehicle') t
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_vehicle_date d WHERE d.date_key=t.date_key);
    INSERT dwh.dim_vehicle_time(time_key,hour_utc)
    SELECT t.time_key,t.time_key/3600
    FROM (SELECT DISTINCT DATEDIFF(SECOND,CONVERT(date,event_utc),event_utc) AS time_key
          FROM #dimension_times WHERE hub_name='vehicle') t
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_vehicle_time d WHERE d.time_key=t.time_key);

    INSERT dwh.dim_vehicle(vehicle_id)
    SELECT DISTINCT v.vehicle_id FROM staging.v_vehicles_validated v
    WHERE v.batch_id = @batch_id AND v.rejection_reason IS NULL
      AND NOT EXISTS (SELECT 1 FROM staging.demo_window w WHERE w.corridor_id=v.corridor_id
                      AND v.event_utc >= w.start_utc AND v.event_utc < w.end_utc)
      AND NOT EXISTS (SELECT 1 FROM dwh.dim_vehicle d WHERE d.vehicle_id = v.vehicle_id);
END;
GO

-- Synapse calls this once after successful Copy and sealing. No timestamp watermark.
CREATE OR ALTER PROCEDURE dwh.usp_load_facts @batch_id uniqueidentifier
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    IF @@TRANCOUNT <> 0 THROW 51011, 'Call this procedure outside another transaction.', 1;

    DECLARE @lock_result int, @hub varchar(40), @total bigint = 0, @rejected bigint = 0,
            @excluded bigint = 0, @inserted bigint = 0, @completed datetime2(7), @sealed datetime2(7);

    BEGIN TRY
        BEGIN TRANSACTION;
        EXEC @lock_result = sys.sp_getapplock @Resource = 'traffic-dwh-load', @LockMode = 'Exclusive',
            @LockOwner = 'Transaction', @LockTimeout = 30000;
        IF @lock_result < 0 THROW 51012, 'Could not acquire the warehouse load lock.', 1;

        SELECT @hub = hub_name, @completed = completed_at_utc, @sealed = sealed_at_utc
        FROM staging.load_batch WITH (UPDLOCK, HOLDLOCK) WHERE batch_id = @batch_id;
        IF @hub IS NULL THROW 51013, 'Unknown batch.', 1;
        IF @completed IS NULL
        BEGIN
            IF @sealed IS NULL THROW 51014, 'Seal the batch after a successful copy.', 1;
            IF (@hub <> 'traffic_events' AND EXISTS (SELECT 1 FROM staging.traffic WHERE batch_id = @batch_id))
               OR (@hub <> 'weather_events' AND EXISTS (SELECT 1 FROM staging.weather WHERE batch_id = @batch_id))
               OR (@hub <> 'vehicle_position_events' AND EXISTS (SELECT 1 FROM staging.vehicles WHERE batch_id = @batch_id))
                THROW 51015, 'Batch contains rows from the wrong source type.', 1;

            EXEC dwh.usp_load_dimensions @batch_id;

            IF @hub = 'traffic_events'
            BEGIN
                SELECT *, CONVERT(bit, 0) AS is_demo,
                       ROW_NUMBER() OVER (
                         PARTITION BY namespace_name, partition_id, sequence_number,
                           CASE WHEN namespace_name IS NULL OR partition_id IS NULL OR partition_id < 0
                                  OR sequence_number IS NULL OR sequence_number < 0 THEN stage_id ELSE 0 END
                         ORDER BY CASE WHEN rejection_reason IS NULL THEN 0 ELSE 1 END, stage_id
                       ) AS identity_rank INTO #traffic
                FROM staging.v_traffic_validated WHERE batch_id = @batch_id;
                SET @total = @@ROWCOUNT;
                INSERT staging.rejected_event(batch_id, stage_id, reason)
                SELECT batch_id, stage_id, rejection_reason FROM #traffic WHERE rejection_reason IS NOT NULL AND identity_rank=1;
                SET @rejected = @@ROWCOUNT;
                UPDATE s SET is_demo = 1 FROM #traffic s
                WHERE s.rejection_reason IS NULL AND s.identity_rank=1 AND EXISTS (SELECT 1 FROM staging.demo_window w WHERE w.corridor_id = s.corridor_id
                              AND s.event_utc >= w.start_utc AND s.event_utc < w.end_utc);
                SET @excluded = @@ROWCOUNT;

                -- First valid staged row wins for a repeated source identity.
                WITH ranked AS (
                    SELECT *, ROW_NUMBER() OVER (PARTITION BY namespace_name, partition_id, sequence_number ORDER BY stage_id) AS rn
                    FROM #traffic WHERE rejection_reason IS NULL AND is_demo = 0 AND identity_rank=1
                )
                INSERT dwh.fact_traffic(batch_id, namespace_name, partition_id, sequence_number, event_utc, date_key, time_key, corridor_key, current_speed_kmh, free_flow_speed_kmh, current_travel_time_sec, free_flow_travel_time_sec, congestion_index, status_label)
                SELECT s.batch_id, s.namespace_name, s.partition_id, s.sequence_number, s.event_utc, CONVERT(date, s.event_utc), DATEDIFF(SECOND, CONVERT(date, s.event_utc), s.event_utc),
                        c.corridor_key, s.current_speed_kmh, s.free_flow_speed_kmh, s.current_travel_time_sec, s.free_flow_travel_time_sec, x.congestion,
                        CASE WHEN s.current_speed_kmh < 15 THEN 'Gridlock' WHEN x.congestion > .70 THEN 'Severe'
                             WHEN x.congestion >= .50 THEN 'Heavy' WHEN x.congestion >= .30 THEN 'Moderate' ELSE 'Free Flow' END
                FROM ranked s
                JOIN dwh.dim_corridor c ON c.corridor_id = s.corridor_id
                CROSS APPLY (VALUES ((s.current_travel_time_sec - s.free_flow_travel_time_sec) /
                                     NULLIF(s.free_flow_travel_time_sec, 0))) x(congestion)
                WHERE s.rn = 1 AND NOT EXISTS (
                    SELECT 1 FROM dwh.fact_traffic f WHERE f.namespace_name = s.namespace_name
                        AND f.partition_id = s.partition_id AND f.sequence_number = s.sequence_number
                );
                SET @inserted = @@ROWCOUNT;
            END

            IF @hub = 'weather_events'
            BEGIN
                SELECT *, CONVERT(bit, 0) AS is_demo,
                       ROW_NUMBER() OVER (
                         PARTITION BY namespace_name, partition_id, sequence_number,
                           CASE WHEN namespace_name IS NULL OR partition_id IS NULL OR partition_id < 0
                                  OR sequence_number IS NULL OR sequence_number < 0 THEN stage_id ELSE 0 END
                         ORDER BY CASE WHEN rejection_reason IS NULL THEN 0 ELSE 1 END, stage_id
                       ) AS identity_rank INTO #weather
                FROM staging.v_weather_validated WHERE batch_id = @batch_id;
                SET @total = @@ROWCOUNT;
                INSERT staging.rejected_event(batch_id, stage_id, reason)
                SELECT batch_id, stage_id, rejection_reason FROM #weather WHERE rejection_reason IS NOT NULL AND identity_rank=1;
                SET @rejected = @@ROWCOUNT;

                -- First valid staged row wins for a repeated source identity.
                WITH ranked AS (
                    SELECT *, ROW_NUMBER() OVER (PARTITION BY namespace_name, partition_id, sequence_number ORDER BY stage_id) AS rn
                    FROM #weather WHERE rejection_reason IS NULL AND is_demo = 0 AND identity_rank=1
                )
                INSERT dwh.fact_weather(batch_id, namespace_name, partition_id, sequence_number, event_utc, date_key, time_key, city, temperature_c, wind_speed_kmh, precipitation_mm, weather_code)
                SELECT s.batch_id, s.namespace_name, s.partition_id, s.sequence_number, s.event_utc, CONVERT(date, s.event_utc), DATEDIFF(SECOND, CONVERT(date, s.event_utc), s.event_utc),
                        s.city, s.temperature_c, s.wind_speed_kmh, s.precipitation_mm, s.weather_code
                FROM ranked s
                WHERE s.rn = 1 AND NOT EXISTS (
                    SELECT 1 FROM dwh.fact_weather f WHERE f.namespace_name = s.namespace_name
                        AND f.partition_id = s.partition_id AND f.sequence_number = s.sequence_number
                );
                SET @inserted = @@ROWCOUNT;
            END

            IF @hub = 'vehicle_position_events'
            BEGIN
                SELECT *, CONVERT(bit, 0) AS is_demo,
                       ROW_NUMBER() OVER (
                         PARTITION BY namespace_name, partition_id, sequence_number,
                           CASE WHEN namespace_name IS NULL OR partition_id IS NULL OR partition_id < 0
                                  OR sequence_number IS NULL OR sequence_number < 0 THEN stage_id ELSE 0 END
                         ORDER BY CASE WHEN rejection_reason IS NULL THEN 0 ELSE 1 END, stage_id
                       ) AS identity_rank INTO #vehicles
                FROM staging.v_vehicles_validated WHERE batch_id = @batch_id;
                SET @total = @@ROWCOUNT;
                INSERT staging.rejected_event(batch_id, stage_id, reason)
                SELECT batch_id, stage_id, rejection_reason FROM #vehicles WHERE rejection_reason IS NOT NULL AND identity_rank=1;
                SET @rejected = @@ROWCOUNT;
                UPDATE s SET is_demo = 1 FROM #vehicles s
                WHERE s.rejection_reason IS NULL AND s.identity_rank=1 AND EXISTS (SELECT 1 FROM staging.demo_window w WHERE w.corridor_id = s.corridor_id
                              AND s.event_utc >= w.start_utc AND s.event_utc < w.end_utc);
                SET @excluded = @@ROWCOUNT;

                -- First valid staged row wins for a repeated source identity.
                WITH ranked AS (
                    SELECT *, ROW_NUMBER() OVER (PARTITION BY namespace_name, partition_id, sequence_number ORDER BY stage_id) AS rn
                    FROM #vehicles WHERE rejection_reason IS NULL AND is_demo = 0 AND identity_rank=1
                )
                INSERT dwh.fact_vehicle_positions(batch_id, namespace_name, partition_id, sequence_number, event_utc, date_key, time_key, corridor_key, vehicle_key, lat, lon, speed_kmh, heading_deg)
                SELECT s.batch_id, s.namespace_name, s.partition_id, s.sequence_number, s.event_utc, CONVERT(date, s.event_utc), DATEDIFF(SECOND, CONVERT(date, s.event_utc), s.event_utc),
                        c.corridor_key, v.vehicle_key, s.lat, s.lon, s.speed_kmh, s.heading_deg
                FROM ranked s
                JOIN dwh.dim_vehicle_corridor c ON c.corridor_id = s.corridor_id
                JOIN dwh.dim_vehicle v ON v.vehicle_id = s.vehicle_id
                WHERE s.rn = 1 AND NOT EXISTS (
                    SELECT 1 FROM dwh.fact_vehicle_positions f WHERE f.namespace_name = s.namespace_name
                        AND f.partition_id = s.partition_id AND f.sequence_number = s.sequence_number
                );
                SET @inserted = @@ROWCOUNT;
            END

            UPDATE staging.load_batch SET completed_at_utc = SYSUTCDATETIME(),
                inserted_rows = @inserted, rejected_rows = @rejected, excluded_rows = @excluded,
                duplicate_rows = @total - @inserted - @rejected - @excluded
            WHERE batch_id = @batch_id;
        END;
        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;
        THROW;
    END CATCH;

    SELECT batch_id, hub_name, inserted_rows, rejected_rows, excluded_rows, duplicate_rows, completed_at_utc
    FROM staging.load_batch WHERE batch_id = @batch_id;
END;
GO
