# system-manager/ — NEXORA system applications

## nexora-system (works)

Four tabs, all reading the running machine:

| tab | what it shows | what it can do |
| --- | --- | --- |
| النظام / System | hostname, distribution, kernel, architecture, CPU, memory, uptime, locale, each mounted disk with free space | refresh |
| الحزم / Packages | installed packages from `dpkg-query` with version and size, searchable | — |
| الخدمات / Services | every systemd service with its state and description | start, stop, restart (with confirmation on stop) |
| التحديثات / Updates | how many packages can be upgraded | refresh package lists, install updates |

Privileged actions go through one helper, never through a shell string built by the
app:

```
pkexec /usr/local/libexec/nexora-system-helper <update-lists|upgrade|service <action> <unit>>
```

The helper whitelists its commands, validates the unit name (`*.service|*.socket|*.timer|*.target`,
no shell metacharacters, no path traversal), refuses to run unless it is root, and
refuses everything else. On the live image the admin password is the Debian live
default, `live`.

### What is verified

- `nexora-system.py --self-test` prints the four data sections from the real machine;
  `tests/test-system-manager.py` asserts they are there and sane (package count,
  memory line, distro line).
- The helper's validation: valid commands accepted, and ten refused cases including
  `cups.service; rm -rf /`, `$(id).service`, `../../etc/passwd`, unknown actions and
  extra arguments. It also refuses to act as non-root.
- Not verified: the GTK window, and the privileged actions end to end in a real
  polkit session. `docs/STATUS.md` says so.

## nexora-welcome (works)

A GTK3 panel that reads the running system and shows: distribution, Debian base,
kernel, architecture, desktop, locale, keyboard layout, timezone, memory and free
disk, with buttons to the documentation, the status file, the issue tracker and the
security check.

## Not started

A NEXORA package manager of its own, driver management, user management, and a
snapshot/rollback feature.
