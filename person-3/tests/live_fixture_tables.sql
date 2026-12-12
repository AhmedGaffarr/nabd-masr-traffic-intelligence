IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%' THROW 51115,'Disposable local database only.',1;
GO
-- Local live-table fixtures matching Roadmap V2; not deployment DDL.
SET NOCOUNT ON;
IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%'
    THROW 51900, 'Refusing to run outside traffic_p3_test_* disposable database!', 1;


CREATE TABLE dbo.live_traffic_status (
    window_end                DATETIME2    NOT NULL,
    corridor_id               VARCHAR(50)  NOT NULL,
    city                      VARCHAR(50)  NOT NULL,
    avg_speed_kmh             FLOAT        NOT NULL,
    free_flow_speed_kmh       FLOAT        NOT NULL,
    avg_travel_time_sec       FLOAT        NOT NULL,
    free_flow_travel_time_sec FLOAT        NOT NULL,
    congestion_index          FLOAT        NOT NULL,
    status_label              VARCHAR(20)  NOT NULL
);
CREATE TABLE dbo.live_weather (
    event_time        DATETIME2   NOT NULL,
    city              VARCHAR(50) NOT NULL,
    temperature_c     FLOAT       NOT NULL,
    wind_speed_kmh    FLOAT       NOT NULL,
    precipitation_mm  FLOAT       NOT NULL,
    weather_code      INT         NOT NULL
);
CREATE TABLE dbo.live_vehicles (
    event_time   DATETIME2   NOT NULL,
    vehicle_id   VARCHAR(30) NOT NULL,
    corridor_id  VARCHAR(50) NOT NULL,
    lat          FLOAT       NOT NULL,
    lon          FLOAT       NOT NULL,
    speed_kmh    FLOAT       NOT NULL,
    heading_deg  INT         NOT NULL
);
CREATE TABLE dbo.traffic_alerts (
    alert_time         DATETIME2   NOT NULL,
    corridor_id        VARCHAR(50) NOT NULL,
    city               VARCHAR(50) NOT NULL,
    alert_type         VARCHAR(30) NOT NULL,
    congestion_index   FLOAT       NOT NULL,
    current_speed_kmh  FLOAT       NOT NULL,
    severity           VARCHAR(20) NOT NULL
);
GO
