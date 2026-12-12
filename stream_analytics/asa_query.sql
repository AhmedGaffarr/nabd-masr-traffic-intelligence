-- NabdMasr: Azure Stream Analytics query (1-minute tumbling windows)
   -- 1. Compute live congestion per corridor (10-minute Tumbling Window, or 1-minute for fast demo)
   WITH TrafficMetrics AS (
   SELECT
       System.Timestamp() AS window_end,
       corridor_id,
       city,
       AVG(CAST(current_speed_kmh AS FLOAT)) AS avg_speed_kmh,
       AVG(CAST(free_flow_speed_kmh AS FLOAT)) AS free_flow_speed_kmh,
       AVG(CAST(current_travel_time_sec AS FLOAT)) AS avg_travel_time_sec,
       AVG(CAST(free_flow_travel_time_sec AS FLOAT)) AS free_flow_travel_time_sec,
       (AVG(CAST(current_travel_time_sec AS FLOAT)) - AVG(CAST(free_flow_travel_time_sec AS FLOAT)))
           / NULLIF(AVG(CAST(free_flow_travel_time_sec AS FLOAT)), 0) AS congestion_index
   FROM TrafficInput TIMESTAMP BY event_time
   GROUP BY corridor_id, city, TumblingWindow(minute, 1)
   )
   -- Output A: Live Traffic Status to Azure SQL
   SELECT
   window_end,
   corridor_id,
   city,
   avg_speed_kmh,
   free_flow_speed_kmh,
   avg_travel_time_sec,
   free_flow_travel_time_sec,
   congestion_index,
   CASE
       WHEN avg_speed_kmh < 15.0 THEN 'Gridlock'
       WHEN congestion_index > 0.70 THEN 'Severe'
       WHEN congestion_index >= 0.50 THEN 'Heavy'
       WHEN congestion_index >= 0.30 THEN 'Moderate'
       ELSE 'Free Flow'
   END AS status_label
   INTO SqlTrafficOutput
   FROM TrafficMetrics

   -- Output B: Traffic Anomaly Alerts to Azure SQL
   SELECT
   window_end AS alert_time,
   corridor_id,
   city,
   CASE
       WHEN avg_speed_kmh < 15.0 THEN 'low_speed'
       ELSE 'high_congestion'
   END AS alert_type,
   congestion_index,
   avg_speed_kmh AS current_speed_kmh,
   'CRITICAL' AS severity
   INTO SqlAlertsOutput
   FROM TrafficMetrics
   WHERE congestion_index > 0.70 OR avg_speed_kmh < 15.0

   -- Output C: Traffic Anomaly Alerts to Real-Time Discord Trigger (Person 3)
   SELECT
   window_end AS alert_time,
   corridor_id,
   city,
   CASE
       WHEN avg_speed_kmh < 15.0 THEN 'low_speed'
       ELSE 'high_congestion'
   END AS alert_type,
   congestion_index,
   avg_speed_kmh AS current_speed_kmh,
   'CRITICAL' AS severity
   INTO AlertFunctionOutput
   FROM TrafficMetrics
   WHERE congestion_index > 0.70 OR avg_speed_kmh < 15.0;

   -- Output D: Live Weather to Azure SQL
   SELECT
   CAST(event_time AS DATETIME) AS event_time,
   city,
   CAST(temperature_c AS FLOAT) AS temperature_c,
   CAST(wind_speed_kmh AS FLOAT) AS wind_speed_kmh,
   CAST(precipitation_mm AS FLOAT) AS precipitation_mm,
   CAST(weather_code AS BIGINT) AS weather_code
   INTO SqlWeatherOutput
   FROM WeatherInput TIMESTAMP BY event_time;

   -- Output E: Live Vehicle GPS to Azure SQL
   SELECT
   CAST(event_time AS DATETIME) AS event_time,
   vehicle_id,
   corridor_id,
   CAST(lat AS FLOAT) AS lat,
   CAST(lon AS FLOAT) AS lon,
   CAST(speed_kmh AS FLOAT) AS speed_kmh,
   CAST(heading_deg AS BIGINT) AS heading_deg
   INTO SqlVehicleOutput
   FROM VehicleInput TIMESTAMP BY event_time;
   ```
