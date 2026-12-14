# installer/ — installing NEXORA OS

**What ships today:** the ISO carries the stock **Debian installer** (live
installer mode, `--debian-installer live`). At boot, the menu has an
**"Install NEXORA OS"** entry next to the live entry; choosing it starts the Debian
installer, which installs the live system to disk. It is the Debian installer:
functional, translated upstream, and **not yet branded as NEXORA**.

There is **no install icon inside the live session** in 0.1.0. Debian does not ship
an in-session installer launcher package any more, and a button that opens nothing
would be exactly the kind of mockup this project refuses to ship.

Honest limitations:

- Installer screens say "Debian", not "NEXORA".
- Installing means rebooting and picking the install entry, not clicking an icon
  inside the running live session.
- No NEXORA-specific partitioning presets, no disk-encryption defaults.
- Installing from the live session is the supported path in 0.1.0.

Next milestone for this directory: either a branded `debian-installer` theme
(cheap, keeps the proven installer) or Calamares (nicer, more moving parts). That
decision is `docs/adr/0005-installer.md`, and it will be made on evidence from the
first hardware tests, not before.
