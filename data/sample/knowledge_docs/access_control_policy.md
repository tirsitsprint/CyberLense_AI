# Access Control Policy (Sample Policy — v1.0)

**Document ID:** POL-AC-001  
**Scope:** University labs, administrative systems, and small-organization IT assets.  
**Status:** Approved Educational Sample

## 1. Principle of Least Privilege
All user and service accounts must receive only the minimum permissions necessary to perform assigned duties. Elevated privileges must never be assigned permanently to standard daily-use accounts.

## 2. Multi-Factor Authentication (MFA)
MFA is required for:
- All administrative dashboards and privileged remote access (SSH, VPN, cloud consoles).
- Email, identity provider, and source-code repository accounts.
- Any external-facing portal handling personal or institutional data.

## 3. Account Lifecycle and Reviews
- Accounts for departing staff, students, or contractors must be disabled within 24 hours of offboarding (immediately for involuntary termination).
- Shared accounts are prohibited unless a documented technical exception exists with password rotation after each use.
- Administrators must conduct quarterly reviews of privileged group memberships and remove stale accounts.

## 4. Credential Hygiene
- Secrets, API keys, and database passwords must be stored in environment variables or a secrets manager, never committed to source control.
- Failed login bursts and logins outside expected working hours should trigger human review, not automatic account deletion.
