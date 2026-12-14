# Developer guide

## Getting started

```bash
git clone https://github.com/AshrafSharif953/nexora-os
cd nexora-os
bash tests/run-all.sh          # seconds, no Debian toolchain needed
```

Then read `docs/ARCHITECTURE.md` and `docs/BUILD.md`.

## Rules this project holds itself to

1. **No mockups presented as features.** If it is not implemented, it says
   "not started" in `docs/STATUS.md` and in its directory README.
2. **No invented test results.** A feature is "works" only when a test or a build
   shows it. Booting is unverified until someone boots it and writes it down.
3. **Minimal and bootable beats rich and broken.** The package lists are small on
   purpose; every addition costs boot time and failure surface.
4. **One source of truth per thing.** Package lists live in `package-lists/`,
   branding assets in `themes/`, applications in their own directories. Nothing is
   copy-pasted into `includes.chroot` by hand; `scripts/stage-branding.sh` does it.
5. **Arabic first.** New UI strings go into the application's string table in
   Arabic and English, Arabic first.

## Adding a Debian package

1. Confirm the exact package name in Debian 13:
   `https://packages.debian.org/trixie/<name>` must return 200.
2. Add it to the right list in `core/live-build/config/package-lists/`
   (`base`, `desktop`, `arabic`, `apps`).
3. Build. A wrong name fails at the `apt` stage with a clear error.

## Adding a NEXORA application

1. Create a directory with a lowercase-hyphenated name.
2. The entry point must be executable, start with a shebang, and degrade instead of
   crashing when a file or tool is missing.
3. Ship a `.desktop` file with `Name` and `Name[ar]`.
4. Add it to `scripts/stage-branding.sh` (install to `/usr/local/bin` and
   `/usr/share/applications`).
5. Add it to the `has_file` list in `scripts/verify-iso.sh` so a build that loses it
   fails instead of shipping.
6. Add it to `tests/test-apps.sh` so it must at least compile.

## Changing the desktop

Edit the xfconf XML under
`core/live-build/config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/`.
After changing a panel layout, log out and back in on a real session before
trusting it: a malformed panel XML degrades the desktop, and only a real login
shows that.

## Style

Shell scripts: `#!/bin/bash` with `set -euo pipefail`, or `#!/bin/sh` with `set -eu`
for the hook that runs inside the chroot. Python: standard library plus PyGObject,
no third-party dependencies in the ISO. Comments explain why, not what.

## Commits

One change per commit, message in the imperative mood, body explaining what was
verified. If a commit changes what `docs/STATUS.md` says, update that file in the
same commit. That file is the contract with the user.
