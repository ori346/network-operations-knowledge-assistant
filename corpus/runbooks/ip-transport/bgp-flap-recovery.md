# Runbook: BGP Flap Recovery

- **Domain:** IP/Transport Troubleshooting
- **ID:** RB-IP-TRAN-001
- **Version:** 3.1
- **Last reviewed:** 2026-10-01

## Purpose

Recover a BGP session that is flapping (repeatedly establishing and
dropping) on a peering or upstream router without disrupting stable traffic.

## Triggers

- `BGP_SESSION_FLAP` alarm: session state changed more than 3 times in
  15 minutes
- Route churn above 1000 prefix withdrawals per minute from a single peer
- NOC dashboard peer session indicator alternating green/red

## Procedure

1. **Confirm the flapping peer.** From the route reflector or edge router,
   run `show bgp summary` and identify the neighbor with an unstable
   established/idle state. Record the flap timestamps.
2. **Check the physical path first.** Verify interface error counters and
   the transport link feeding the session (see RB-ALM-002). A flapping BGP
   session is usually a symptom of a flapping link — do not dampen BGP
   before the link is checked.
3. **Check TCP keepalives.** Confirm hold-time and keepalive timers match
   the peer's configuration. Mismatched timers (e.g., local 180s hold vs.
   peer 60s) cause periodic drops under light load.
4. **Apply route dampening.** If the peer itself is unstable and the session
   must be preserved, apply BGP route dampening with the standard profile:
   suppress threshold 1000, reuse threshold 750, half-life 15 minutes,
   maximum suppress 60 minutes. Do not set half-life above 15 minutes
   without Traffic Engineering approval.
5. **Graceful restart.** If maintenance on the peer is scheduled, enable
   graceful restart so forwarding is preserved while the session
   re-establishes.
6. **Verify stability.** Monitor for 30 minutes after the last flap. Export
   the flap history to the incident ticket.

## Escalation criteria

- Customer-visible impact (prefix reachability loss) at any time → Shift Lead
  immediately.
- Flapping persists after dampening and link checks → escalate to IP
  Transport Engineering (tier 2).
- iBGP mesh instability across multiple route reflectors → invoke the Major
  Incident bridge.

## References

- RB-ALM-002 (transport link degradation)
- Dampening standard profile, IP transport configuration guide ch. 9
