-- Proposed decoded-event contract. Install once in a sandbox after dbo.dim_corridors exists.
CREATE SCHEMA staging;
GO
CREATE SCHEMA dwh;
GO

CREATE TABLE staging.load_batch (
    batch_id uniqueidentifier NOT NULL PRIMARY KEY,
    hub_name varchar(40) NOT NULL CHECK (hub_name IN ('traffic_events','weather_events','vehicle_position_events')),
    capture_file nvarchar(1024) NOT NULL,
    file_key binary(32) NOT NULL UNIQUE,
    CONSTRAINT CK_load_batch_file_key CHECK (file_key = HASHBYTES('SHA2_256', capture_file)),
    created_at_utc datetime2(7) NOT NULL DEFAULT SYSUTCDATETIME(),
    sealed_at_utc datetime2(7) NULL,
    completed_at_utc datetime2(7) NULL,
    inserted_rows bigint NULL,
    rejected_rows bigint NULL,
    excluded_rows bigint NULL,
    duplicate_rows bigint NULL
);
GO

CREATE TABLE staging.traffic (
    stage_id bigint IDENTITY PRIMARY KEY,
    batch_id uniqueidentifier NOT NULL,
    namespace_name nvarchar(256) NULL,
    partition_id int NULL,
    sequence_number bigint NULL,
    ingested_at_utc datetime2(7) NOT NULL DEFAULT SYSUTCDATETIME(),
    event_time nvarchar(100) NULL,
    corridor_id nvarchar(4000) NULL,
    city nvarchar(4000) NULL,
    current_speed_kmh nvarchar(4000) NULL,
    free_flow_speed_kmh nvarchar(4000) NULL,
    current_travel_time_sec nvarchar(4000) NULL,
    free_flow_travel_time_sec nvarchar(4000) NULL,
    CONSTRAINT FK_staging_traffic_batch FOREIGN KEY (batch_id) REFERENCES staging.load_batch(batch_id)
);
CREATE INDEX IX_staging_traffic_batch ON staging.traffic(batch_id, stage_id);
GO

CREATE TABLE staging.weather (
    stage_id bigint IDENTITY PRIMARY KEY,
    batch_id uniqueidentifier NOT NULL,
    namespace_name nvarchar(256) NULL,
    partition_id int NULL,
    sequence_number bigint NULL,
    ingested_at_utc datetime2(7) NOT NULL DEFAULT SYSUTCDATETIME(),
    event_time nvarchar(100) NULL,
    city nvarchar(4000) NULL,
    temperature_c nvarchar(4000) NULL,
    wind_speed_kmh nvarchar(4000) NULL,
    precipitation_mm nvarchar(4000) NULL,
    weather_code nvarchar(4000) NULL,
    CONSTRAINT FK_staging_weather_batch FOREIGN KEY (batch_id) REFERENCES staging.load_batch(batch_id)
);
CREATE INDEX IX_staging_weather_batch ON staging.weather(batch_id, stage_id);
GO

CREATE TABLE staging.vehicles (
    stage_id bigint IDENTITY PRIMARY KEY,
    batch_id uniqueidentifier NOT NULL,
    namespace_name nvarchar(256) NULL,
    partition_id int NULL,
    sequence_number bigint NULL,
    ingested_at_utc datetime2(7) NOT NULL DEFAULT SYSUTCDATETIME(),
    event_time nvarchar(100) NULL,
    vehicle_id nvarchar(4000) NULL,
    corridor_id nvarchar(4000) NULL,
    lat nvarchar(4000) NULL,
    lon nvarchar(4000) NULL,
    speed_kmh nvarchar(4000) NULL,
    heading_deg nvarchar(4000) NULL,
    CONSTRAINT FK_staging_vehicles_batch FOREIGN KEY (batch_id) REFERENCES staging.load_batch(batch_id)
);
CREATE INDEX IX_staging_vehicles_batch ON staging.vehicles(batch_id, stage_id);
GO

CREATE TABLE staging.rejected_event (
    batch_id uniqueidentifier NOT NULL REFERENCES staging.load_batch(batch_id),
    stage_id bigint NOT NULL,
    reason varchar(100) NOT NULL,
    rejected_at_utc datetime2(7) NOT NULL DEFAULT SYSUTCDATETIME(),
    PRIMARY KEY (batch_id, stage_id)
);
CREATE TABLE staging.demo_window (
    demo_id int IDENTITY PRIMARY KEY,
    corridor_id varchar(50) NOT NULL REFERENCES dbo.dim_corridors(corridor_id),
    start_utc datetime2(7) NOT NULL,
    end_utc datetime2(7) NOT NULL,
    reason nvarchar(400) NULL,
    CHECK (start_utc < end_utc)
);
GO

CREATE TABLE dwh.dim_corridor (
    corridor_key int IDENTITY PRIMARY KEY,
    corridor_id varchar(50) NOT NULL UNIQUE,
    display_name varchar(100) NOT NULL,
    city varchar(50) NOT NULL,
    lat float NOT NULL,
    lon float NOT NULL
);
CREATE TABLE dwh.dim_date (
    date_key date PRIMARY KEY,
    day_of_week tinyint NOT NULL CHECK (day_of_week BETWEEN 1 AND 7)
);
CREATE TABLE dwh.dim_time (
    time_key int PRIMARY KEY CHECK (time_key BETWEEN 0 AND 86399),
    hour_utc tinyint NOT NULL CHECK (hour_utc BETWEEN 0 AND 23)
);
CREATE TABLE dwh.dim_vehicle (
    vehicle_key int IDENTITY PRIMARY KEY,
    vehicle_id nvarchar(30) NOT NULL UNIQUE
);
GO

-- Each analytical star has its own dimensions; calendars retain UTC semantics.
CREATE TABLE dwh.dim_weather_city (
    city nvarchar(50) NOT NULL PRIMARY KEY,
    country nvarchar(50) NOT NULL DEFAULT N'Egypt'
);
GO

CREATE TABLE dwh.dim_weather_date (
    date_key date NOT NULL PRIMARY KEY,
    day_of_week tinyint NOT NULL CHECK (day_of_week BETWEEN 1 AND 7)
);
GO

CREATE TABLE dwh.dim_weather_time (
    time_key int NOT NULL PRIMARY KEY CHECK (time_key BETWEEN 0 AND 86399),
    hour_utc tinyint NOT NULL CHECK (hour_utc BETWEEN 0 AND 23)
);
GO

CREATE TABLE dwh.dim_vehicle_corridor (
    corridor_key int IDENTITY NOT NULL PRIMARY KEY,
    corridor_id varchar(50) NOT NULL UNIQUE,
    display_name varchar(100) NOT NULL,
    city varchar(50) NOT NULL,
    lat float NOT NULL,
    lon float NOT NULL
);
GO

CREATE TABLE dwh.dim_vehicle_date (
    date_key date NOT NULL PRIMARY KEY,
    day_of_week tinyint NOT NULL CHECK (day_of_week BETWEEN 1 AND 7)
);
GO

CREATE TABLE dwh.dim_vehicle_time (
    time_key int NOT NULL PRIMARY KEY CHECK (time_key BETWEEN 0 AND 86399),
    hour_utc tinyint NOT NULL CHECK (hour_utc BETWEEN 0 AND 23)
);
GO

CREATE TABLE dwh.fact_traffic (
    fact_key bigint IDENTITY PRIMARY KEY,
    batch_id uniqueidentifier NOT NULL REFERENCES staging.load_batch(batch_id),
    namespace_name nvarchar(256) NOT NULL,
    partition_id int NOT NULL,
    sequence_number bigint NOT NULL,
    event_utc datetime2(7) NOT NULL,
    date_key date NOT NULL REFERENCES dwh.dim_date(date_key),
    time_key int NOT NULL REFERENCES dwh.dim_time(time_key),
    corridor_key int NOT NULL REFERENCES dwh.dim_corridor(corridor_key),
    current_speed_kmh float NOT NULL,
    free_flow_speed_kmh float NOT NULL,
    current_travel_time_sec float NOT NULL,
    free_flow_travel_time_sec float NOT NULL,
    congestion_index float NOT NULL,
    status_label varchar(12) NOT NULL,
    CONSTRAINT UQ_fact_traffic_source UNIQUE (namespace_name, partition_id, sequence_number)
);
CREATE INDEX IX_fact_traffic_utc ON dwh.fact_traffic(event_utc);
GO

CREATE TABLE dwh.fact_weather (
    fact_key bigint IDENTITY PRIMARY KEY,
    batch_id uniqueidentifier NOT NULL REFERENCES staging.load_batch(batch_id),
    namespace_name nvarchar(256) NOT NULL,
    partition_id int NOT NULL,
    sequence_number bigint NOT NULL,
    event_utc datetime2(7) NOT NULL,
    date_key date NOT NULL REFERENCES dwh.dim_weather_date(date_key),
    time_key int NOT NULL REFERENCES dwh.dim_weather_time(time_key),
    city nvarchar(50) NOT NULL REFERENCES dwh.dim_weather_city(city),
    temperature_c float NOT NULL,
    wind_speed_kmh float NOT NULL,
    precipitation_mm float NOT NULL,
    weather_code int NOT NULL,
    CONSTRAINT UQ_fact_weather_source UNIQUE (namespace_name, partition_id, sequence_number)
);
CREATE INDEX IX_fact_weather_utc ON dwh.fact_weather(event_utc);
GO

CREATE TABLE dwh.fact_vehicle_positions (
    fact_key bigint IDENTITY PRIMARY KEY,
    batch_id uniqueidentifier NOT NULL REFERENCES staging.load_batch(batch_id),
    namespace_name nvarchar(256) NOT NULL,
    partition_id int NOT NULL,
    sequence_number bigint NOT NULL,
    event_utc datetime2(7) NOT NULL,
    date_key date NOT NULL REFERENCES dwh.dim_vehicle_date(date_key),
    time_key int NOT NULL REFERENCES dwh.dim_vehicle_time(time_key),
    corridor_key int NOT NULL REFERENCES dwh.dim_vehicle_corridor(corridor_key),
    vehicle_key int NOT NULL REFERENCES dwh.dim_vehicle(vehicle_key),
    lat float NOT NULL,
    lon float NOT NULL,
    speed_kmh float NOT NULL,
    heading_deg int NOT NULL,
    CONSTRAINT UQ_fact_vehicle_positions_source UNIQUE (namespace_name, partition_id, sequence_number)
);
CREATE INDEX IX_fact_vehicle_positions_utc ON dwh.fact_vehicle_positions(event_utc);
GO
