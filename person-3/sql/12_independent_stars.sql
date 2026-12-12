-- Standalone or inside upgrade.sql. No rows are deleted or merged.
SET XACT_ABORT ON;
DECLARE @owns_transaction bit=CASE WHEN @@TRANCOUNT=0 THEN 1 ELSE 0 END;
BEGIN TRY
    IF @owns_transaction=1 BEGIN TRANSACTION;
    DECLARE @lock_result int;
    EXEC @lock_result=sys.sp_getapplock @Resource='traffic-dwh-load',@LockMode='Exclusive',
        @LockOwner='Transaction',@LockTimeout=30000;
    IF @lock_result<0 THROW 51200,'Could not acquire warehouse migration lock.',1;
    IF OBJECT_ID(N'dwh.dim_weather_city',N'U') IS NULL
        CREATE TABLE dwh.dim_weather_city (
    city nvarchar(50) NOT NULL PRIMARY KEY,
    country nvarchar(50) NOT NULL DEFAULT N'Egypt'
        );
    IF OBJECT_ID(N'dwh.dim_weather_date',N'U') IS NULL
        CREATE TABLE dwh.dim_weather_date (
    date_key date NOT NULL PRIMARY KEY,
    day_of_week tinyint NOT NULL CHECK (day_of_week BETWEEN 1 AND 7)
        );
    IF OBJECT_ID(N'dwh.dim_weather_time',N'U') IS NULL
        CREATE TABLE dwh.dim_weather_time (
    time_key int NOT NULL PRIMARY KEY CHECK (time_key BETWEEN 0 AND 86399),
    hour_utc tinyint NOT NULL CHECK (hour_utc BETWEEN 0 AND 23)
        );
    IF OBJECT_ID(N'dwh.dim_vehicle_corridor',N'U') IS NULL
        CREATE TABLE dwh.dim_vehicle_corridor (
    corridor_key int IDENTITY NOT NULL PRIMARY KEY,
    corridor_id varchar(50) NOT NULL UNIQUE,
    display_name varchar(100) NOT NULL,
    city varchar(50) NOT NULL,
    lat float NOT NULL,
    lon float NOT NULL
        );
    IF OBJECT_ID(N'dwh.dim_vehicle_date',N'U') IS NULL
        CREATE TABLE dwh.dim_vehicle_date (
    date_key date NOT NULL PRIMARY KEY,
    day_of_week tinyint NOT NULL CHECK (day_of_week BETWEEN 1 AND 7)
        );
    IF OBJECT_ID(N'dwh.dim_vehicle_time',N'U') IS NULL
        CREATE TABLE dwh.dim_vehicle_time (
    time_key int NOT NULL PRIMARY KEY CHECK (time_key BETWEEN 0 AND 86399),
    hour_utc tinyint NOT NULL CHECK (hour_utc BETWEEN 0 AND 23)
        );

    INSERT dwh.dim_weather_city(city)
    SELECT city FROM (
        SELECT city FROM dbo.dim_corridors UNION SELECT city FROM dwh.fact_weather
    ) c WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_weather_city d WHERE d.city=c.city);
    -- Preserve existing GPS keys only while migrating a legacy shared FK.
    -- Already independent stars may allocate their surrogate keys differently.
    DECLARE @legacy_vehicle bit=CASE WHEN EXISTS (
        SELECT 1 FROM sys.foreign_keys WHERE parent_object_id=OBJECT_ID('dwh.fact_vehicle_positions')
          AND referenced_object_id=OBJECT_ID('dwh.dim_corridor')
    ) THEN 1 ELSE 0 END;
    IF @legacy_vehicle=1
    BEGIN
        SET IDENTITY_INSERT dwh.dim_vehicle_corridor ON;
        INSERT dwh.dim_vehicle_corridor(corridor_key,corridor_id,display_name,city,lat,lon)
        SELECT c.corridor_key,c.corridor_id,c.display_name,c.city,c.lat,c.lon FROM dwh.dim_corridor c
        WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_vehicle_corridor d WHERE d.corridor_id=c.corridor_id);
        SET IDENTITY_INSERT dwh.dim_vehicle_corridor OFF;
        IF EXISTS (SELECT 1 FROM dwh.fact_vehicle_positions f
               JOIN dwh.dim_corridor old_c ON old_c.corridor_key=f.corridor_key
               JOIN dwh.dim_vehicle_corridor new_c ON new_c.corridor_id=old_c.corridor_id
               WHERE new_c.corridor_key<>f.corridor_key)
            THROW 51030,'Conflicting GPS dimension keys require a reviewed migration.',1;
    END
    ELSE
        INSERT dwh.dim_vehicle_corridor(corridor_id,display_name,city,lat,lon)
        SELECT c.corridor_id,c.display_name,c.city,c.lat,c.lon FROM dbo.dim_corridors c
        WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_vehicle_corridor d WHERE d.corridor_id=c.corridor_id);

    INSERT dwh.dim_weather_date(date_key,day_of_week)
    SELECT DISTINCT old_d.date_key,old_d.day_of_week FROM dwh.fact_weather f
    JOIN dwh.dim_date old_d ON old_d.date_key=f.date_key
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_weather_date d WHERE d.date_key=f.date_key);
    INSERT dwh.dim_weather_time(time_key,hour_utc)
    SELECT DISTINCT old_t.time_key,old_t.hour_utc FROM dwh.fact_weather f
    JOIN dwh.dim_time old_t ON old_t.time_key=f.time_key
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_weather_time t WHERE t.time_key=f.time_key);

    INSERT dwh.dim_vehicle_date(date_key,day_of_week)
    SELECT DISTINCT old_d.date_key,old_d.day_of_week FROM dwh.fact_vehicle_positions f
    JOIN dwh.dim_date old_d ON old_d.date_key=f.date_key
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_vehicle_date d WHERE d.date_key=f.date_key);
    INSERT dwh.dim_vehicle_time(time_key,hour_utc)
    SELECT DISTINCT old_t.time_key,old_t.hour_utc FROM dwh.fact_vehicle_positions f
    JOIN dwh.dim_time old_t ON old_t.time_key=f.time_key
    WHERE NOT EXISTS (SELECT 1 FROM dwh.dim_vehicle_time t WHERE t.time_key=f.time_key);

    DECLARE @targets TABLE(fact sysname,col sysname,old_dim sysname NULL,new_dim sysname,fk sysname);
    INSERT @targets VALUES
    ('fact_weather','date_key','dim_date','dim_weather_date','FK_weather_star_date'),
    ('fact_weather','time_key','dim_time','dim_weather_time','FK_weather_star_time'),
    ('fact_weather','city',NULL,'dim_weather_city','FK_weather_star_city'),
    ('fact_vehicle_positions','date_key','dim_date','dim_vehicle_date','FK_vehicle_star_date'),
    ('fact_vehicle_positions','time_key','dim_time','dim_vehicle_time','FK_vehicle_star_time'),
    ('fact_vehicle_positions','corridor_key','dim_corridor','dim_vehicle_corridor','FK_vehicle_star_corridor');
    DECLARE @fact sysname,@col sysname,@old_dim sysname,@new_dim sysname,@fk sysname,@drop sysname,@sql nvarchar(max);
    DECLARE links CURSOR LOCAL FAST_FORWARD FOR SELECT fact,col,old_dim,new_dim,fk FROM @targets;
    OPEN links;
    FETCH NEXT FROM links INTO @fact,@col,@old_dim,@new_dim,@fk;
    WHILE @@FETCH_STATUS=0
    BEGIN
        SET @drop=NULL;
        SELECT @drop=k.name FROM sys.foreign_keys k
        JOIN sys.foreign_key_columns kc ON kc.constraint_object_id=k.object_id
        WHERE k.parent_object_id=OBJECT_ID(N'dwh.'+@fact)
          AND k.referenced_object_id=OBJECT_ID(N'dwh.'+@old_dim)
          AND COL_NAME(kc.parent_object_id,kc.parent_column_id)=@col;
        IF @drop IS NOT NULL
        BEGIN
            SET @sql=N'ALTER TABLE dwh.'+QUOTENAME(@fact)+N' DROP CONSTRAINT '+QUOTENAME(@drop)+N';';
            EXEC sys.sp_executesql @sql;
        END;
        IF NOT EXISTS (
            SELECT 1 FROM sys.foreign_keys k JOIN sys.foreign_key_columns kc ON kc.constraint_object_id=k.object_id
            WHERE k.parent_object_id=OBJECT_ID(N'dwh.'+@fact)
              AND k.referenced_object_id=OBJECT_ID(N'dwh.'+@new_dim)
              AND COL_NAME(kc.parent_object_id,kc.parent_column_id)=@col
        )
        BEGIN
            SET @sql=N'ALTER TABLE dwh.'+QUOTENAME(@fact)+N' WITH CHECK ADD CONSTRAINT '+QUOTENAME(@fk)
                    +N' FOREIGN KEY ('+QUOTENAME(@col)+N') REFERENCES dwh.'+QUOTENAME(@new_dim)+N'('+QUOTENAME(@col)+N');';
            EXEC sys.sp_executesql @sql;
        END;
        FETCH NEXT FROM links INTO @fact,@col,@old_dim,@new_dim,@fk;
    END;
    CLOSE links;
    DEALLOCATE links;
    IF EXISTS (
        SELECT 1 FROM sys.foreign_keys k
        WHERE k.parent_object_id IN (OBJECT_ID('dwh.fact_weather'),OBJECT_ID('dwh.fact_vehicle_positions'))
          AND (k.is_disabled=1 OR k.is_not_trusted=1)
    ) THROW 51031,'A migrated foreign key is disabled or untrusted.',1;
    IF @owns_transaction=1 COMMIT;
END TRY
BEGIN CATCH
    IF XACT_STATE()<>0 ROLLBACK;
    THROW;
END CATCH;
GO
