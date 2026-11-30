# Runbook: BTS Failure Escalation Criteria

- **Domain:** Escalation & Vendor Coordination
- **ID:** RB-ESC-001
- **Version:** 2.0
- **Last reviewed:** 2026-08-30

## Purpose

Define when a BTS (base transceiver station) failure must be escalated
beyond the standard field-dispatch flow, and to whom.

## Escalation criteria (any one triggers escalation)

| Condition | Escalate to | Deadline |
|-----------|-------------|----------|
| BTS covers hospital or emergency-services area | Shift Lead + duty manager | Immediately |
| BTS down for more than 4 hours with no field ETA | Shift Lead | At the 4-hour mark |
| BTS is a shared-infrastructure site (railway, utility) | Site sharing coordinator | Within 1 hour |
| 3+ BTS failures in the same BSC/RNC area within 1 hour | Shift Lead + RAN duty engineer | Immediately |
| Suspected vendor equipment fault (repeat hardware failure, same unit, 2+ times in 30 days) | Vendor TAC (see RB-ESC-002) | Within 24 hours |
| VIP site (stadium during event, government facility) | Duty manager | Immediately |

## Procedure

1. **Match against the table.** On every BTS failure ticket update, re-check
   the criteria above. Escalation is the NOC engineer's responsibility —
   do not wait for the field team to escalate.
2. **Open the escalation.** Create an escalation entry linked to the
   incident with: site ID, failure summary, alarm history, current field
   status, and the matched criterion.
3. **Notify the recipient.** Phone for `Immediately` deadlines, ticket
   notification for others. Phone contact requires verbal confirmation of
   ownership — an unanswered call is not a completed escalation.
4. **Hand over cleanly.** The escalation recipient owns the next action;
   the NOC keeps monitoring and updating the ticket. Do not close the
   original incident when escalating.
5. **Review.** Escalations are reviewed in the daily operations review.
   Missed escalations are treated as process incidents.

## Non-escalation guidance

- Single BTS, standard coverage area, field dispatch on the way, ETA within
  4 hours → no escalation; monitor only.
- Planned maintenance outage (change ticket exists) → no escalation; the
  change window governs.

## References

- RB-ALM-001 (cell site outage triage — the upstream process)
- RB-ESC-002 (vendor TAC engagement)
- Escalation policy section 4.2
