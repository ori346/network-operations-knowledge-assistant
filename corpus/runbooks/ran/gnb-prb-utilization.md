# Runbook: gNB High PRB Utilization

- **Domain:** RAN Operations
- **ID:** RB-RAN-001
- **Version:** 2.2
- **Last reviewed:** 2026-09-20

## Purpose

Diagnose and relieve sustained high physical resource block (PRB)
utilization on a 5G gNB that risks blocking new admissions.

## Triggers

- `PRB_UTIL_HIGH`: downlink PRB utilization above 85% on any cell for
  15 minutes
- Admission control rejecting RRC setup requests (`AC_REJECT` counter
  rising)
- User-plane throughput complaints from the cell's coverage area

## Procedure

1. **Confirm the cell and direction.** Pull per-cell PRB counters (DL and
   UL) for the last hour from the OAM. Verify the alarm is not a measurement
   artifact by checking a second data source (PM file vs. realtime counter).
2. **Check active load.** List connected UEs and per-bearer throughput. More
   than 400 connected UEs on a single cell indicates a coverage hole in a
   neighbor — check neighbor cell status before adding capacity.
3. **Neighbor/coverage check.** Verify neighbor relations and neighbor cell
   power. A recently powered-down or tilted neighbor shifts load to this
   cell. If a neighbor is down, restoring it is the fix — do not retune this
   cell first.
4. **Energy-saving override.** If symbol/frame-based energy saving reduced
   capacity during peak hours, temporarily override the energy-saving
   schedule for the cell.
5. **Carrier addition.** If sustained load is genuine, enable the secondary
   carrier if the site has licensed-but-inactive spectrum. Coordinate with
   Spectrum Management for intra-band carrier activation.
6. **Traffic steering.** As a stopgap, adjust load-balancing thresholds to
   steer edge UEs to co-located LTE or neighboring NR cells.

## Escalation criteria

- AC rejection rate above 5% of RRC attempts → Shift Lead and RAN duty
  engineer.
- High utilization on 10+ cells in the same cluster → capacity review with
  RAN Planning (suspect event traffic or a neighbor outage).
- Any VIP site (stadium, government) at threshold → immediate RAN duty
  engineer engagement.

## References

- RB-RAN-002 (O-RU firmware mismatch — can cause false utilization counters)
- Spectrum Management activation process, RAN operations guide ch. 5
