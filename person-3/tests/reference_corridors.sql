IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%' THROW 51115,'Disposable local database only.',1;
GO
-- 1. Static Corridor Reference Table
CREATE TABLE dbo.dim_corridors (
    corridor_id     VARCHAR(50)  PRIMARY KEY,
    display_name    VARCHAR(100) NOT NULL,
    city            VARCHAR(50)  NOT NULL,
    lat             FLOAT        NOT NULL,
    lon             FLOAT        NOT NULL
);

INSERT INTO dbo.dim_corridors (corridor_id, display_name, city, lat, lon) VALUES
('ring_road',           'Ring Road',             'Cairo',      30.0880, 31.3290),
('october_bridge',      '6th of October Bridge', 'Cairo',      30.0561, 31.2394),
('corniche_el_nil',     'Corniche El Nil',       'Cairo',      30.0444, 31.2286),
('salah_salem',         'Salah Salem Road',      'Cairo',      30.0680, 31.2980),
('26_july_corridor',    '26th of July Corridor', 'Cairo',      30.0609, 31.1850),
('alexandria_corniche', 'Alexandria Corniche',   'Alexandria', 31.2094, 29.9097);
