# ADR 0006 — brand the Debian installer in place instead of adopting Calamares

**Status:** accepted (2026-12-14), supersedes the "unbranded" part of ADR 0005

## Context

0.1.0 and 0.2.0 shipped the stock Debian installer: it works, and it says "Debian"
everywhere. The round asked for NEXORA identity in the install screens — name, logo,
Arabic text — and for the installer to keep working.

Two realistic routes:

1. **Calamares**, a distribution-independent installer. It is packaged in Debian
   trixie and is designed for exactly this: branding is a directory of files
   (`branding.desc`, logo, wallpaper, stylesheet) and a `settings.conf` listing
   modules.
2. **Brand the Debian installer in place**: replace the banner image inside the
   installer initrds, and preseed the language, keyboard and timezone so the installer
   comes up in Arabic.

## Decision

Brand the Debian installer in place. Do not adopt Calamares in this milestone.

## Reasons

- **Size.** The ISO is 2,105,671,680 bytes against GitHub's 2,147,483,648-byte release
  limit: 41,811,968 bytes of headroom. Calamares plus its Qt/KPMcore dependency chain
  is tens of megabytes installed. Adding it means deleting real applications from the
  image, and the image is a preview whose whole point is that it is downloadable.
- **Risk.** Calamares replaces partitioning, bootloader and user setup with its own
  modules. Nothing in this project has ever run an installer end to end on hardware;
  swapping the installer for a second, less-tested one would trade a known-working
  path for an unknown one, in the same round that a boot test was being introduced.
- **What branding actually needs.** The graphical installer draws one banner image at
  the top of every screen (`usr/share/graphics/logo_debian.png`, 800×75) and takes its
  language from debconf. Replacing that file and preseedding the locale gives the
  visible identity (mark, name, Arabic UI, Egyptian keyboard, Cairo timezone) with a
  220 KB change and no new moving parts.
- **It is verifiable.** `scripts/brand-installer.py` rewrites the initrd in place and
  `tests/test-installer-branding.py` proves the archive stays valid and that the hook
  wires the preseed in. The CI boot test then boots the installer entry and
  screenshots it.

## Consequences

- The installer's **text strings** still say "Debian Installer", and its colours are
  Debian's. Only the banner, the boot menu labels and the language are NEXORA's. That
  is recorded in `docs/STATUS.md` rather than glossed over.
- Changing those strings means building custom udebs, which is a build-pipeline
  project of its own.
- If a later milestone has the size budget and a hardware test rig, Calamares becomes
  the better long-term answer for a fully branded install. That decision is reopened
  then, not now.
- The ISO keeps the Debian installer's proven partitioning and bootloader code, which
  is what makes "the installer still works" a claim this project can stand behind.
