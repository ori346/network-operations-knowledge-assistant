# Runbook: MME SCTP Association Flapping (EPC)

- **Domain:** Core Network (5GC/EPC)
- **ID:** RB-CORE-002
- **Version:** 1.6
- **Last reviewed:** 2026-05-28

## Purpose

Stabilize flapping SCTP associations between the EPC MME and eNodeBs,
which cause attach failures and session drops in the legacy LTE domain.

## Triggers

- `SCTP_ASSOC_FLAP`: any MME-eNodeB association changing state more than
  4 times in 15 minutes
- Spike in combined S1 attach/TAU failures correlating with association
  drops
- eNodeB `S1_ENB_LOG` reporting repeated SCTP restarts

## Procedure

1. **Localize the endpoint.** Identify the eNodeB and MME pair from the
   association table. Single eNodeB against a healthy MME → eNodeB or
   transport side issue. Many eNodeBs against one MME → MME-side issue.
2. **Check transport first.** SCTP over a degrading transport path flaps
   exactly like this. Run through RB-ALM-002 checks for the eNodeB's
   backhaul before touching S1 parameters.
3. **Verify heartbeat timers.** Confirm `SCTP_HEARTBEAT_INTERVAL` (eNodeB)
   and `RMAX_INACTIVITY` / path-max-retransmits settings match the standard
   profile: heartbeat 30 seconds, path max retransmits 5, association max
   retransmits 8. Mismatched values cause slow-flap patterns.
4. **Check MME signaling load.** If the MME CPU is above 75%, heartbeats
   are missed and associations time out — treat as MME congestion and
   shift eNodeBs to the peer MME pool element before adjusting timers.
5. **Controlled re-association.** For a stuck association, remove and
   re-add the peer on the eNodeB side during low traffic. One attempt
   only; repeated re-association attempts amplify UE attach storms.
6. **Verify and document.** Confirm the association holds for 30 minutes.
   Record timer values and transport findings in the ticket.

## Escalation criteria

- Attach success rate below 98% in the affected tracking area → Shift Lead.
- Both MME pool elements affected → Core duty manager; consider S1
  flexible-alarm mode.
- eNodeB requires site visit → field dispatch per RB-ALM-001 process.

## References

- RB-ALM-002 (transport degradation — check before S1 changes)
- RB-CORE-001 (registration storms — attach surges after recovery)
