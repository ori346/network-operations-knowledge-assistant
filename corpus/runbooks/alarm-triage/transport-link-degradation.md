# Runbook: Transport Link Degradation

- **Domain:** Alarm Triage & Incident Response
- **ID:** RB-ALM-002
- **Version:** 2.0
- **Last reviewed:** 2026-09-02

## Purpose

Handle errored-second and latency alarms on transport links (fiber and
microwave) before they escalate to full link failure.

## Triggers

- `LINK_ES` (errored seconds) exceeding 300 per 15-minute interval
- `LINK_LATENCY` above 80 ms sustained for 10 minutes on a backhaul link
- `MW_RAIN_FADE` warning on microwave links during precipitation

## Procedure

1. **Quantify the degradation.** Pull 24-hour performance counters for the
   link. Compare errored seconds, SES, and UAS against the previous week's
   baseline.
2. **Identify the segment.** Use OTDR traces for fiber or the microwave
   performance monitor to localize the degraded segment to a specific hop.
3. **Rain fade handling.** For microwave links with `MW_RAIN_FADE`, switch to
   the lower modulation profile (adaptive modulation) and monitor. Rain fade
   typically self-resolves; no dispatch is required unless the link drops
   fully for more than 15 minutes.
4. **Fiber degradation.** For fiber, if the OTDR shows a new reflection or
   loss point, create a transport work order referencing the fiber span and
   distance-to-fault.
5. **Traffic protection.** Verify protection switching engaged (1+1 or ring).
   If unprotected traffic is affected, notify the affected site clusters.
6. **Correlate.** Check whether adjacent links in the same duct/route show
   degradation — multiple links point to a common physical cause (construction
   cut, splice cabinet flood).

## Escalation criteria

- Link utilization on remaining capacity above 85% → traffic engineering
  review before further degradation.
- Two or more spans in the same route degraded → treat as a potential route
  cut, invoke the fiber emergency process.
- Degradation unresolved after 4 hours → escalate to Transport Engineering.

## References

- RB-IP-TRAN-001 (full transport loss)
- Fiber emergency process, section 7
