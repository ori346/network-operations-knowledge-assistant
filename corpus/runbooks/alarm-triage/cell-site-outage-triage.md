# Runbook: Cell Site Outage Triage

- **Domain:** Alarm Triage & Incident Response
- **ID:** RB-ALM-001
- **Version:** 1.3
- **Last reviewed:** 2026-08-14

## Purpose

Standard triage procedure for a cell site reporting a full or partial outage
(multiple correlated alarms: site down, transmission loss, power alarm).

## Triggers

- `SITE_DOWN` critical alarm on a single cell site
- Three or more alarms on the same site within a 5-minute window
- NOC dashboard shows the site red with no OAM reachability

## Procedure

1. **Acknowledge and classify (within 5 minutes).** Open an incident ticket,
   classify as `Major` if the site covers a high-priority area (hospital,
   transport corridor, event venue), otherwise `Minor`.
2. **Check power.** If a `POWER_FAIL` or `BATTERY_LOW` alarm is present,
   confirm rectifier status via the site's DC monitoring panel. Battery
   autonomy is 4 hours on standard sites, 8 hours on generator-equipped sites.
3. **Check transmission.** If the microwave or fiber link to the site is down,
   escalate to IP/Transport with runbook `RB-IP-TRAN-001`.
4. **Check for planned works.** Query the change calendar for the site ID and
   neighboring hub site. If works are in progress, contact the field team
   before dispatching.
5. **Remote reset attempt.** If OAM is reachable, perform one (1) controlled
   reset of the affected unit. Do not repeat the reset — a second failure
   within 30 minutes means dispatch a field technician.
6. **Dispatch.** Create a field dispatch with priority matching the incident
   class. Attach the alarm history export and site access details.

## Escalation criteria

- Site not restored within 2 hours of dispatch → escalate to Shift Lead.
- 5 or more sites in the same cluster down simultaneously → invoke the
  Major Incident bridge and suspect the hub site or regional transport.
- Hospital or emergency-services coverage affected → immediate Shift Lead
  escalation regardless of duration.

## References

- RB-IP-TRAN-001 (transport loss triage)
- Escalation policy section 4.2 (incident classification)
