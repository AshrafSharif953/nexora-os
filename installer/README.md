# installer/ — installing NEXORA OS

**What ships today:** the ISO carries the stock **Debian installer** (live
installer mode, `--debian-installer live`) plus `live-installer-launcher`, which
puts "Install NEXORA OS" in the application menu. Running it installs the live
system to disk. It is the Debian installer: functional, translated upstream, and
**not yet branded as NEXORA**.

Honest limitations:

- Installer screens say "Debian", not "NEXORA".
- No NEXORA-specific partitioning presets, no disk-encryption defaults.
- Installing from the live session is the supported path in 0.1.0.

Next milestone for this directory: either a branded `debian-installer` theme
(cheap, keeps the proven installer) or Calamares (nicer, more moving parts). That
decision is `docs/adr/0005-installer.md`, and it will be made on evidence from the
first hardware tests, not before.
