# Runbook: MPLS LSP Congestion Management

- **Domain:** IP/Transport Troubleshooting
- **ID:** RB-IP-TRAN-002
- **Version:** 1.8
- **Last reviewed:** 2026-07-19

## Purpose

Relieve congestion on MPLS label-switched paths carrying mobile backhaul
traffic when utilization crosses alerting thresholds.

## Triggers

- `LSP_UTIL_HIGH`: LSP utilization above 80% for 15 minutes
- Queue drops above 0.1% of offered packets on any class-of-service queue
- Latency across the LSP above the class-of-service SLA (e.g., 30 ms for
  voice-bearer queues)

## Procedure

1. **Identify the LSP and traffic class.** From the MPLS-TE dashboard,
   record the LSP name, head-end and tail-end routers, and which
   class-of-service queue is congested.
2. **Rule out a protection event.** Check whether an LSP in the same tunnel
   group has rerouted (FRR active). Congestion after a reroute usually means
   backup bandwidth is undersized — proceed to step 4.
3. **Check for traffic spikes.** Compare the current offered rate against a
   7-day baseline. A x2 spike often correlates with a synchronized backup
   window or a signaling storm (see RB-CORE-001).
4. **Rebalance LSPs.** If parallel paths have headroom, re-signal the
   congested LSP with a lower reserved bandwidth so CSPF re-routes part of
   the demand. Apply changes one LSP at a time, 5-minute observation between
   changes.
5. **Raise bandwidth.** If all parallel paths are above 70%, raise a
   capacity request to Transport Planning with the 7-day utilization report.
   Emergency capacity adds require Shift Lead sign-off.
6. **Verify.** Confirm queue drops return to 0 and latency returns within
   SLA for 30 minutes. Close the alarm with the actions taken.

## Escalation criteria

- Voice-bearer queue drops above 1% → Shift Lead immediately (call traffic
  at risk).
- Congestion unresolvable within 2 hours → Transport Planning escalation.
- Multiple tunnel groups congested region-wide → Major Incident bridge.

## References

- RB-CORE-001 (AMF registration storm — a known signaling-spike cause)
- Class-of-service policy matrix, transport configuration guide ch. 12
