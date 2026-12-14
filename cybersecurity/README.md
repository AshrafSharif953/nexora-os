# cybersecurity/ — NEXORA security centre

## nexora-security-check (works, command line)

A read-only report on the running system: firewall rules, AppArmor state, Secure
Boot, LUKS volumes, sudo members, the kernel hardening values NEXORA sets, failed
systemd units, and pending upgrades. Arabic output when the locale is Arabic.
Exit code 1 only if a check reports FAIL.

```bash
nexora-security-check
```

It changes nothing and needs no root.

## Not started

The graphical security centre, a firewall profile, AppArmor enforcement profiles,
and any automatic remediation. Those come after the base image is verified; a
security panel that only draws toggles would be worse than the honest CLI above.
