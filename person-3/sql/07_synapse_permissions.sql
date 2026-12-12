-- Existing Synapse managed identity only. No users or role memberships created.
IF DATABASE_PRINCIPAL_ID(N'syn-traffic-intelligence') IS NULL
    THROW 51023, 'Database owner must first provision the verified Synapse managed identity.', 1;
GRANT CONNECT TO [syn-traffic-intelligence];
GRANT EXECUTE ON OBJECT::staging.usp_begin_file TO [syn-traffic-intelligence];
GRANT EXECUTE ON OBJECT::staging.usp_seal_file TO [syn-traffic-intelligence];
GRANT EXECUTE ON OBJECT::dwh.usp_load_facts TO [syn-traffic-intelligence];
GRANT SELECT,INSERT ON OBJECT::staging.traffic TO [syn-traffic-intelligence];
GRANT SELECT,INSERT ON OBJECT::staging.weather TO [syn-traffic-intelligence];
GRANT SELECT,INSERT ON OBJECT::staging.vehicles TO [syn-traffic-intelligence];
GRANT SELECT,INSERT ON OBJECT::staging.capture_raw TO [syn-traffic-intelligence];
-- No DELETE, UPDATE, ALTER, db_owner or direct fact-table grants are required.
