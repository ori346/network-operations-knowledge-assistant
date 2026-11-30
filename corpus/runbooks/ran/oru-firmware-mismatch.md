# Runbook: O-RU Firmware Mismatch

- **Domain:** RAN Operations
- **ID:** RB-RAN-002
- **Version:** 1.4
- **Last reviewed:** 2026-06-30

## Purpose

Detect and remediate an O-RAN radio unit (O-RU) running firmware that does
not match the version certified for the O-DU software release.

## Triggers

- `RU_FW_MISMATCH` alarm from the O-DU's O-RU management layer
- M-plane session repeatedly dropping after an O-DU upgrade
- Cell performance counters missing or zero after maintenance (suspect
  false PRB/utilization readings — see RB-RAN-001)

## Procedure

1. **Inventory the mismatch.** Query the O-RAN manager for all O-RUs
   reporting firmware other than the certified version for the current O-DU
   release. Record O-RU serial, site, current version, and certified
   version.
2. **Classify the delta.**
   - *Minor delta* (same branch, patch level differs): remediate in the
     next maintenance window.
   - *Major delta* (different branch or certified-list miss): treat as
     urgent — M-plane instability can take cells down under load.
3. **Check impact.** For each affected O-RU, check cell availability and
   counters since the mismatch appeared. Any availability drop below 99.9%
   promotes the case to urgent regardless of delta class.
4. **Schedule the upgrade.** Create a change request to flash the certified
   firmware via the O-RU M-plane software management procedure. Flashing
   takes 20-30 minutes per O-RU; the cell is down during the flash.
5. **Flash during low traffic.** Execute in the site's low-traffic window
   (02:00-05:00 local). Verify the O-RU rejoins the M-plane session and
   counters resume before leaving the change open.
6. **Post-check.** After 24 hours, verify no M-plane session drops and cell
   counters are consistent.

## Escalation criteria

- Cells down because of M-plane instability → RAN duty engineer now.
- More than 20 O-RUs mismatched after an O-DU upgrade → likely a bad
  upgrade bundle; escalate to RAN Engineering and the O-DU vendor.
- Flash failing twice on the same O-RU → hardware RMA path with the O-RU
  vendor.

## References

- RB-RAN-001 (gNB high PRB utilization)
- Vendor coordination runbook RB-ESC-002 (hardware RMA process)
