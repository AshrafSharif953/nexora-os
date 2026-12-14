# ADR 0005 — ship the stock Debian installer in 0.1.0

**Status:** accepted for 0.1.0; to be revisited in milestone 2

## Context

The brief asks for an installer with NEXORA branding: disk selection, partitioning,
user creation, timezone, keyboard, bootloader, recovery. Debian already has all of
that, translated and tested. Branding it means either theming `debian-installer`
(which requires building installer udebs) or switching to Calamares (a big external
dependency with its own partitioning module).

## Decision

For 0.1.0, build with `--debian-installer live`: the ISO carries the real Debian
installer and a boot menu entry for it, renamed to "Install NEXORA OS" by the
binary hook. The installer itself is unbranded, and there is no in-session install
icon (Debian no longer ships an installer launcher package).

## Reasons

- It works today, and it installs a system that boots. That beats a branded installer
  that does not.
- It keeps the ISO reproducible without a second build pipeline for udebs.
- The live-installer path is what Debian's own live images ship, so the failure modes
  are known.

## Consequences

- Users see "Debian" during installation. `installer/README.md` and
  `docs/STATUS.md` say this outright instead of implying otherwise.
- No NEXORA-specific partitioning presets and no encryption default.
- Milestone 2 picks between theming `debian-installer` and adopting Calamares, with
  the decision recorded by amending this ADR.
