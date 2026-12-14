# ADR 0004 — branding through includes and hooks, not a fork

**Status:** accepted (2026-12-14)

## Context

A remix can brand itself in two ways: fork the base and patch it, or stay a
configuration on top of it. The first produces a distinctive image that rots the
moment upstream changes. The second stays maintainable by one person.

## Decision

Branding lives in three places, all of them text files in this repository:

1. `core/live-build/config/includes.chroot/` — files copied verbatim into the live
   filesystem (desktop configs, lightdm, sysctl, issue/motd).
2. `core/live-build/config/hooks/live/*.hook.chroot` — one hook that runs inside the
   chroot and applies system-level settings (locale, keyboard, timezone, plymouth
   default, permissions).
3. `scripts/stage-branding.sh` — copies `themes/`, `system-manager/` and
   `cybersecurity/` into the build tree and writes `os-release` with the build
   version.

A binary hook (`binary_local-hooks/`) renames the boot menu entries, because those
files only exist after the binary stage.

## Reasons

- Every branded artifact is reviewable in a diff.
- Upgrading the Debian base is `--distribution` change plus whatever breaks, not a
  merge of a fork.
- The version string lives in one environment variable, not in ten files.

## Consequences

- Some Debian branding survives (the installer, some GRUB strings, `debian_version`).
  `docs/STATUS.md` lists what is still Debian-coloured rather than hiding it.
- Anything that cannot be expressed as a file or a hook needs a real patch series,
  which is a new ADR when it happens.
