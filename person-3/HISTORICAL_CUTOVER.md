# Verified historical cutover — 12 December 2026

Both historical views were switched to DWH after local tests and warehouse coverage checks. A real matching weather Capture file was loaded through the existing raw/seal/load procedures; repeating the completed file did not increase fact counts. This was a bounded manual load, not a new Synapse pipeline run.

The verified snapshot contains 18 traffic, 6 weather and 3,978 vehicle facts (4,002 total), 12 baseline groups and two weather-comparison groups. Six traffic observations have matched weather; twelve do not. One observed traffic date is available, not seven complete days. Only Clear conditions are represented in the matched sample.

Four user-confirmed finished demo events were separately registered using actual source times and observed ASA labels. Source rows were retained; intervening normal observations stayed eligible. Real operational intervals/evidence and account-specific data are kept outside this source package. A fresh effective Synapse ingestion/replay remains pending.
