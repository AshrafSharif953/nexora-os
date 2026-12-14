# ADR 0002 — XFCE as the desktop environment

**Status:** accepted (2026-12-14)

## Context

The brief asks for a distinctive desktop. Writing a desktop environment from
scratch is out of scope by every measure (time, team, maintenance), so NEXORA
configures and brands an existing one. The choice decides ISO size, boot time,
hardware reach and how much of the look we can control.

## Decision

**XFCE 4.20** from Debian trixie, branded as NEXORA.

## Reasons

- Small and fast: an ISO around 2 GB instead of 3 GB+, and it boots on the low-end
  laptops that are common where this distribution is aimed.
- Fully themeable with plain GTK CSS and xfconf XML — no plugin SDK, no shell
  extensions to maintain, and every branding file is a text file in this repository.
- No compositing requirement, so it works on machines without working GPU drivers.
- GTK honours RTL and the Arabic locale without special handling.

## Alternatives considered

- **GNOME**: the heaviest option, opinionated about extensions, and branding it
  fights the platform.
- **KDE Plasma**: the most themeable and the most "distinctive", but the ISO grows by
  about a gigabyte and Plasma's configuration surface is much larger than what one
  person can keep coherent.
- **A custom shell on top of a minimal compositor**: that is a desktop environment
  project. Rejected for the same reason as writing one from scratch.

## Consequences

- XFCE's look is XFCE's; NEXORA identity is a theme, a panel layout and a wallpaper,
  not a new interaction model. `docs/STATUS.md` and the README say so plainly.
- If a future milestone wants a more distinctive shell, Plasma becomes the more
  likely base, and that is a new ADR.
