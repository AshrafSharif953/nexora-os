# Security policy

## Supported versions

| version | supported |
| --- | --- |
| 0.1.x (developer preview) | yes, best effort |
| anything older | no |

0.1.0 is a developer preview. It is not hardened, it is not audited, and it should
not hold data you cannot lose.

## Reporting

See `security/SECURITY.md`. Private report through the repository's Security tab,
or a public issue if the report is not sensitive.

## What NEXORA actually does for security today

| Measure | State |
| --- | --- |
| Debian security archive enabled in the build | yes (`deb.debian.org/debian-security`) |
| Kernel hardening (sysctl) | `dmesg_restrict`, `kptr_restrict=2`, `ptrace_scope=1`, `tcp_syncookies`, `rp_filter`, `protected_hardlinks`, `protected_symlinks` |
| Firewall | **not configured** |
| AppArmor | installed with the kernel, **not enforcing** |
| Secure Boot | not signed; the ISO boots in whatever mode the firmware allows |
| Disk encryption | available only through the stock installer, not a default |
| Automatic updates | none; Debian's normal `apt` flow applies |
| Passwords | the live session has none, as is standard for live images |
| Telemetry | none. Nothing in this distribution phones home |

The read-only posture report is `nexora-security-check`.

## The honest summary

A live ISO with no firewall, no enforced MAC and no signed boot chain is a
development image, not a hardened system. The sysctl baseline in
`etc/sysctl.d/90-nexora-hardening.conf` is real but small, and this policy file
exists so nobody mistakes it for more than it is. Hardening work is scheduled after
the base image is verified on hardware; it will be listed in `docs/STATUS.md` as it
lands.
