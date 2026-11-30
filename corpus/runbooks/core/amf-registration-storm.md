# Runbook: AMF Registration Storm

- **Domain:** Core Network (5GC)
- **ID:** RB-CORE-001
- **Version:** 2.5
- **Last reviewed:** 2026-10-12

## Purpose

Contain a surge of registration requests overwhelming the 5G AMF (access
and mobility management function), typically after a regional RAN or
transport recovery event.

## Triggers

- `AMF_REG_RATE`: registration requests above 2000/second cluster-wide
  (normal peak: 400/second)
- AMF CPU above 80% with growing N1 message queue depth
- Rising `REG_REJECT` with cause codes 22 (congestion) — UEs retrying make
  the storm worse

## Procedure

1. **Confirm the scope.** Check whether the registrations are clustered in
   one AMF region or all regions. A single region points to a RAN/transport
   recovery re-attaching a pocket of UEs; all regions suggests a
   network-wide event (e.g., core-adjacent DNS or NRF failure).
2. **Check the origin.** Correlate start time with recent alarms — a
   recovered hub site or gNB cluster re-attaching thousands of UEs at once
   is the most common cause (see RB-ALM-001, RB-IP-TRAN-001).
3. **Enable admission shaping.** In the AMF, enable registration
   throttling: cap new registration processing at 1200/second with a
   4-second backoff indication toward RAN. UEs receiving backoff retry
   later, flattening the storm.
4. **Do not restart the AMF.** A restart drops all registered UEs in the
   region and guarantees a larger storm on recovery. Restarts require
   Core duty manager approval.
5. **Monitor signaling links.** Watch N2 (AMF-gNB) SCTP association loads
   and N11 (AMF-SMF) PFCP session establishment rates. If SMF falls behind,
   coordinate with RB-CORE-002 handling before increasing the AMF cap.
6. **Step the cap back up.** Once the queue depth drains below 20%, raise
   the throttle cap in 400/second increments every 10 minutes until
   disabled. Verify `REG_REJECT` returns to zero.

## Escalation criteria

- Storm lasting more than 30 minutes after throttling → Core duty manager.
- KPI impact (registration success rate below 95%) → open a customer-impact
  incident and notify the Major Incident manager.
- Suspected signaling DoS (non-conforming source addresses) → security
  team engagement; do not throttle legitimate traffic first.

## References

- RB-ALM-001 (cell site outage — common storm origin)
- RB-IP-TRAN-002 (LSP congestion during storm recovery)
