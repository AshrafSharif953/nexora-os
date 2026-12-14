# Building the NEXORA ISO

Two ways: GitHub Actions (what actually produces the release artifact) or your own
Debian 13 machine.

## Requirements

- Debian 13 (trixie) amd64 host or container, root, ~12 GB free disk.
- `live-build` (1:20250505 or newer), `debootstrap`, `squashfs-tools`, `xz-utils`.
- Network access to `deb.debian.org` while building (packages are downloaded fresh).

An Ubuntu host will not do: `live-build` from Ubuntu is too old for trixie. Use the
container path below instead of installing packages on an Ubuntu machine.

## GitHub Actions (recommended)

Push to `main`, or run the **Build ISO** workflow manually (`workflow_dispatch`,
with an `installer` input: `live` or `none`).

The workflow runs the build inside a `debian:trixie` container on the runner:

```
docker run --rm --privileged -v "$PWD":/build -w /build debian:trixie bash -c '
  apt-get update &&
  apt-get install -y --no-install-recommends \
    live-build debootstrap apt-utils syslinux-common isolinux syslinux-efi \
    grub-pc-bin grub-efi-amd64-bin mtools dosfstools squashfs-tools xz-utils bzip2 \
    ca-certificates file &&
  bash scripts/ci-build.sh'
```

The bootloader and ISO tools (`isolinux`, `syslinux-efi`, `grub-*-bin`, `mtools`,
`dosfstools`) are only Recommends of `live-build`, so they have to be named
explicitly when installing with `--no-install-recommends`.

`--privileged` is required because `debootstrap` mounts `/proc`, `/sys` and `/dev`
inside the chroot.

Outputs of a successful run:

- artifact `nexora-os-<version>-amd64` containing the ISO and `SHA256SUMS`
  (artifacts need a GitHub login to download), and
- the rolling prerelease **nightly** with the same ISO attached (public download).

## On your own machine

```bash
sudo apt install live-build debootstrap apt-utils syslinux-common isolinux \
  syslinux-efi grub-pc-bin grub-efi-amd64-bin mtools dosfstools squashfs-tools \
  xz-utils bzip2 ca-certificates file
git clone https://github.com/AshrafSharif953/nexora-os
cd nexora-os
sudo NEXORA_VERSION=0.1.0 NEXORA_INSTALLER=live bash scripts/build-iso.sh
```

Result: `dist/nexora-os-0.1.0-amd64.iso` and `dist/SHA256SUMS`.

Expect 30–60 minutes and about 10 GB of disk. `xz` compression of the squashfs is
the slow part; `NEXORA_COMPRESSION=zstd` would cut the time if you edit
`core/live-build/auto/config`.

Build without the installer (smaller, live-only):

```bash
sudo NEXORA_INSTALLER=none bash scripts/build-iso.sh
```

## What the build does, step by step

1. `tests/check-repo.sh` — structure, syntax, permissions.
2. Copy `core/live-build/{auto,config}` into `build/`.
3. `scripts/stage-branding.sh build` — copies themes, applications and installer
   launcher into `build/config/includes.chroot`, writes `etc/os-release` with the
   version from the environment.
4. `lb config` — runs `auto/config`, which sets Debian trixie, the Arabic locale in
   the boot command line, the ISO label, xz compression and the installer mode.
5. `lb build` — debootstrap, install the package lists, run the chroot hook, build
   the binary tree, bootloaders, squashfs and the hybrid ISO.
6. The ISO is moved to `dist/`, checksummed, and `scripts/verify-iso.sh` opens the
   squashfs to prove the branding and the Arabic configuration are really inside.

## Changing things

| To change | Edit |
| --- | --- |
| packages in the ISO | `core/live-build/config/package-lists/*.list.chroot` |
| locale, keyboard, timezone, hostname | `hooks/live/0100-nexora-branding.hook.chroot` |
| boot parameters, ISO label, compression | `core/live-build/auto/config` |
| desktop layout, theme, wallpaper | `desktop/README.md` and `themes/` |
| version string | the `NEXORA_VERSION` environment variable (CI: workflow `env:`) |

## When the build fails

The workflow log names the failing step. `lb build` fails loudly at the `apt` stage
if a package name does not exist, and at the chroot hook stage if a hook returns
non-zero. Fix the file, push, and the next run rebuilds from scratch — nothing is
cached between runs, so a failure is reproducible.
