# ADR 0001 — Debian 13 (trixie) as the base distribution

**Status:** accepted (2026-12-14)

## Context

NEXORA needs a base that is stable, fully Arabic-capable, buildable without a paid
infrastructure, and has a packaging ecosystem big enough that we do not have to
write an office suite.

## Decision

Build on **Debian 13 "trixie"**, amd64, areas `main contrib non-free
non-free-firmware`.

## Reasons

- Debian is the reference implementation of the `.deb` ecosystem; every tool a
  remix needs (live-build, debootstrap, apt) is native to it.
- Arabic support is complete and boring: locale, fonts, hunspell, Firefox and
  LibreOffice language packs are all in the archive.
- `non-free-firmware` covers the wifi and graphics firmware that laptops in this
  region actually need; leaving it out produces an image that cannot connect.
- The Debian security archive gives us a real update path without inventing one.

## Alternatives considered

- **Ubuntu base**: larger, snaps in the default desktop, and a live-build version on
  the host that fights the target release. More moving parts, no benefit here.
- **Arch base**: rolling release means an ISO that goes stale in weeks and a support
  burden this project cannot carry.
- **Build from scratch (LFS)**: months of work before the first boot, and no security
  update path at the end of it.

## Consequences

- The release cadence follows Debian's, roughly two years between bases.
- Packages are older than upstream. That is the point: predictable.
- Anything Debian will not ship, NEXORA has to package itself (`packages/`).
