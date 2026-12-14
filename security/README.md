# security/ — security policy and hardening

- `SECURITY.md` — how to report a vulnerability in NEXORA OS.
- `docs/SECURITY-POLICY.md` — what the distribution promises, and what it does not.

The hardening that ships today is one file:
`core/live-build/config/includes.chroot/etc/sysctl.d/90-nexora-hardening.conf`.
Every value in it is conservative enough for a live session; nothing there breaks
a normal desktop.

The read-only posture report users can run is `nexora-security-check`
(see `cybersecurity/`). Automated remediation, a firewall profile and AppArmor
enforcement profiles are not implemented.
