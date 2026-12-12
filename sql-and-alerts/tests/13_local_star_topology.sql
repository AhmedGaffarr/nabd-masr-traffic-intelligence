-- Local-only assertions: three independent analytical stars, ten owned dimensions.
IF DB_NAME() NOT LIKE 'traffic[_]p3[_]test[_]%'
    THROW 51115,'Disposable local database only.',1;
DECLARE @expected TABLE(fact sysname,dimension sysname,col sysname);
INSERT @expected VALUES
('fact_traffic','dim_corridor','corridor_key'),
('fact_traffic','dim_date','date_key'),
('fact_traffic','dim_time','time_key'),
('fact_weather','dim_weather_city','city'),
('fact_weather','dim_weather_date','date_key'),
('fact_weather','dim_weather_time','time_key'),
('fact_vehicle_positions','dim_vehicle','vehicle_key'),
('fact_vehicle_positions','dim_vehicle_corridor','corridor_key'),
('fact_vehicle_positions','dim_vehicle_date','date_key'),
('fact_vehicle_positions','dim_vehicle_time','time_key');
DECLARE @actual TABLE(fact sysname,dimension sysname,col sysname);
INSERT @actual
SELECT OBJECT_NAME(k.parent_object_id),OBJECT_NAME(k.referenced_object_id),
       COL_NAME(c.parent_object_id,c.parent_column_id)
FROM sys.foreign_keys k JOIN sys.foreign_key_columns c ON c.constraint_object_id=k.object_id
WHERE k.parent_object_id IN (OBJECT_ID('dwh.fact_traffic'),OBJECT_ID('dwh.fact_weather'),OBJECT_ID('dwh.fact_vehicle_positions'))
  AND OBJECT_SCHEMA_NAME(k.referenced_object_id)='dwh';
IF EXISTS(SELECT * FROM @actual EXCEPT SELECT * FROM @expected)
   OR EXISTS(SELECT * FROM @expected EXCEPT SELECT * FROM @actual)
    THROW 51141,'Fact-to-dimension topology does not match three independent stars.',1;
IF EXISTS(SELECT dimension FROM @actual GROUP BY dimension HAVING COUNT(DISTINCT fact)>1)
    THROW 51142,'Analytical dimension is still shared across facts.',1;
IF EXISTS(SELECT 1 FROM sys.foreign_keys WHERE parent_object_id IN (
    OBJECT_ID('dwh.fact_traffic'),OBJECT_ID('dwh.fact_weather'),OBJECT_ID('dwh.fact_vehicle_positions'))
    AND (is_disabled=1 OR is_not_trusted=1))
    THROW 51143,'Fact FK is disabled or untrusted.',1;
PRINT 'PASS: traffic/weather/vehicle independent stars, ten dimensions, zero shared analytical dimensions.';
GO
