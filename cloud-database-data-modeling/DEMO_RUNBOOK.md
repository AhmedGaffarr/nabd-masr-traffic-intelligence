# Cloud Database & Data Modeling: controlled jam presentation

Do not run these steps as part of installation or an automated test. They describe a deliberately coordinated presentation run. Installation does not start ASA, send an event, post to Discord, or register an exclusion.

1. Record the actual synthetic event's `event_time` in UTC and its `corridor_id`. For several synthetic events, keep the earliest and latest timestamps.
2. Show the live jam on the dashboard and its Discord alert first. Leave the new exclusion unregistered during that display: live views apply `staging.demo_window` immediately.
3. After that live segment finishes, the database/modeling owner calls the helper below with the actual event times and `@display_finished=1`. The default value is 0 and refuses early registration. The helper is idempotent and computes an exclusion end two minutes after the actual end's minute, covering ASA's next-minute `window_end` with an exclusive upper boundary. Across midnight it advances the date correctly. Do not calculate the padding manually.

```sql
-- EXAMPLE ONLY: replace both times with the actual recorded UTC event times.
EXEC staging.usp_record_demo
    @corridor_id='ring_road',
    @demo_start_utc='2026-12-12T10:28:41.1234567',
    @demo_end_utc='2026-12-12T10:28:59.9',
    @display_finished=1,
    @reason=N'Defense controlled jam';
```

The example produces end_utc `2026-12-12T10:30:00`; therefore an ASA label `10:29:00` is excluded. The helper rejects end times more than 30 seconds ahead of SQL UTC, unknown corridors and reversed times. It cannot observe the presentation itself: the database/modeling owner supplies the display-finished acknowledgement after showing the jam.

4. Verify the returned interval, then run the agreed historical Copy → seal → load activities. Confirm the synthetic traffic is counted as excluded, not inserted. The padded corridor interval also suppresses traffic/GPS observations in that short interval, so avoid unrelated real-data comparisons in the padded period. Original source rows remain available for evidence.
   Inspect the actual SQL `window_end`/alert label too: late-event adjustment can move it beyond the nominal next minute. The helper's fixed padding cannot guarantee coverage of arbitrarily shifted labels. If an actual label falls outside the registered interval, record a reviewed supplemental/corrected interval using the source event and observed label, with an exclusive end after that label. Do not move the original event timestamp to conceal the difference. Production-specific correction scripts and real demo intervals are retained locally; they are not part of this source package.
5. Stop ASA after the approved presentation/test window. This runbook does not authorize or start a paid test itself.

No additional Synapse permissions are needed: the pipeline still calls begin/seal/load only. Recording demo windows is an operation for the database/modeling owner using the existing authorized database account.
