# Incident Response Quick Guide (Sample Guide — v1.0)

**Document ID:** GUI-IR-002  
**Audience:** Security analysts, students, and IT responders.  
**Status:** Approved Educational Sample

## 1. Preparation
Maintain an up-to-date asset inventory, contact list, offline backups, and documented escalation paths. Ensure logs and alert timestamps are synchronized using NTP so investigations remain coherent.

## 2. Detection and Triage
- Treat automated alerts and ML anomaly scores as investigation leads, **never** as confirmed proof of compromise.
- Verify the affected asset's role, owner, and environment (`production`, `staging`, `lab`) before escalating.
- Correlate unusual activity with scheduled maintenance, backups, software updates, or legitimate research jobs.

## 3. Containment
Before isolating a host or disabling a service, confirm impact with the asset owner whenever safe to do so. Capture volatile evidence and relevant logs before rebooting or wiping affected systems. Short-term containment includes revoking compromised tokens, blocking confirmed malicious indicators, or placing the host on a restricted VLAN.

## 4. Eradication and Recovery
Patch or reconfigure the root cause, rotate any potentially exposed credentials, and restore from verified clean backups when integrity cannot be trusted. Monitor restored systems closely during an observation window.

## 5. Post-Incident Lessons Learned
Hold a blameless review within 5 business days of closing a confirmed incident. Document timeline, root cause, detection gaps, false positives encountered, and prioritized follow-up actions.
