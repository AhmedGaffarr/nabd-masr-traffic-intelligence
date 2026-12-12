-- The database/modeling owner runs this helper AFTER showing the synthetic jam on the live map,
-- and BEFORE importing its Capture files. No demo is registered on install.
CREATE OR ALTER PROCEDURE staging.usp_record_demo
    @corridor_id varchar(50),
    @demo_start_utc datetime2(7),
    @demo_end_utc datetime2(7),
    @display_finished bit = 0,
    @reason nvarchar(250) = N'Controlled presentation jam'
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    IF @@TRANCOUNT<>0 THROW 51017, 'Record the demo outside another transaction.',1;
    IF @display_finished IS NULL OR @display_finished<>1
        THROW 51025, 'Finish showing the live jam before registering its exclusion.',1;
    IF @demo_start_utc IS NULL OR @demo_end_utc IS NULL OR @demo_end_utc<@demo_start_utc
       OR @demo_end_utc>DATEADD(SECOND,30,SYSUTCDATETIME())
        THROW 51026, 'Supply the actual UTC start/end of a finished demo.',1;
    IF NOT EXISTS (SELECT 1 FROM dbo.dim_corridors WHERE corridor_id=@corridor_id)
        THROW 51027, 'Unknown demo corridor.',1;

    -- ASA labels its one-minute windows with the NEXT minute boundary.
    -- Two minutes after the end's minute covers that label with an exclusive end,
    -- even when the producer event occurred exactly on a minute boundary.
    DECLARE @exclusion_end datetime2(7)=DATEADD(MINUTE,2,DATETIME2FROMPARTS(
        YEAR(@demo_end_utc),MONTH(@demo_end_utc),DAY(@demo_end_utc),
        DATEPART(HOUR,@demo_end_utc),DATEPART(MINUTE,@demo_end_utc),0,0,7)),
        @demo_id int;
    BEGIN TRY
        BEGIN TRANSACTION;
        SELECT @demo_id=MIN(demo_id) FROM staging.demo_window WITH (UPDLOCK,HOLDLOCK)
        WHERE corridor_id=@corridor_id AND start_utc=@demo_start_utc AND end_utc=@exclusion_end;
        IF @demo_id IS NULL
        BEGIN
            INSERT staging.demo_window(corridor_id,start_utc,end_utc,reason)
            VALUES (@corridor_id,@demo_start_utc,@exclusion_end,
                    CONCAT(@reason,N'; actual event end UTC ',CONVERT(nvarchar(33),@demo_end_utc,126),
                           N'; ASA minute padding applied'));
            SET @demo_id=CONVERT(int,SCOPE_IDENTITY());
        END;
        COMMIT;
    END TRY
    BEGIN CATCH
        IF XACT_STATE()<>0 ROLLBACK;
        THROW;
    END CATCH;
    SELECT demo_id,corridor_id,start_utc,end_utc,reason FROM staging.demo_window WHERE demo_id=@demo_id;
END;
GO
