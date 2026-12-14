# ADR 0003 — live-build, executed inside a Debian container on GitHub Actions

**Status:** accepted (2026-12-14)

## Context

The ISO has to be reproducible by anyone from the repository, and it has to be
built automatically on infrastructure that costs nothing.

## Decision

`live-build` (Debian's own tool) driven by `core/live-build/auto/config`, executed
inside a `debian:trixie` Docker container on a GitHub-hosted `ubuntu-24.04` runner.

## Reasons

- `live-build` is what Debian itself uses to build its live images; its failure modes
  are documented and its output is a hybrid ISO that boots on BIOS and UEFI.
- Running the build inside the matching Debian container removes the classic remix
  trap: an Ubuntu host with an `live-build` too old for the target release, failing in
  ways that look like configuration bugs. The container is the version the config was
  written against.
- `docker run --privileged` is available on GitHub-hosted runners, and `debootstrap`
  needs mount privileges inside the chroot.
- No paid service, no self-hosted runner, no cache to invalidate.

## Alternatives considered

- **Build on the Ubuntu runner directly**: fails on tool version mismatch, and
  installing a Debian `live-build` on Ubuntu is a dependency swamp.
- **debootstrap by hand**: more control, but reimplementing live-build's bootloader,
  squashfs and ISO stages is weeks of work for no user-visible benefit.
- **Docker/Podman image builders (mkosi, debos)**: good tools, less familiar to
  anyone who has remixed a Debian image before, and the Arabic/branding work would be
  the same either way.

## Consequences

- Builds take 30–60 minutes, mostly xz compression, and start from scratch every time.
- The workflow needs `permissions: contents: write` to attach the ISO to the nightly
  release.
- A local build requires a Debian 13 host or container; `docs/BUILD.md` says so
  instead of pretending an Ubuntu laptop will work.
