# Release notes

## 0.1.0 "Nawah" — developer preview (2026-12-14)

The first buildable milestone. It produces a real hybrid ISO from a Debian 13
(trixie) base with NEXORA's identity and Arabic defaults.

### Included

- Debian 13 (trixie) amd64 base, hybrid ISO (BIOS + UEFI), xz-compressed squashfs.
- XFCE 4.20 desktop configured as NEXORA: Whisker menu with the NEXORA mark, dark
  panel, Arabic clock, dark GTK theme, NEXORA wallpaper.
- Arabic first: `ar_EG.UTF-8` locale, `eg,us` keyboard with `Alt+Shift`, Africa/Cairo
  timezone, Noto and Amiri Arabic fonts, Arabic spell-check, Firefox Arabic
  language pack.
- Identity: `NEXORA OS` in `/etc/os-release`, custom `/etc/issue` and `/etc/motd`,
  logo, wallpaper, GTK 3 and GTK 4 theme, lightdm login screen, plymouth boot
  splash, renamed boot menu entries.
- Applications: Firefox ESR, Thunar, Mousepad, Ristretto, Evince, File Roller,
  Galculator, XFCE Terminal — plus NEXORA Welcome and NEXORA Security Check.
- Not in the image: LibreOffice. It pushes the ISO past the 2 GiB limit GitHub
  allows for a release download. `sudo apt install libreoffice-writer
  libreoffice-calc` adds it, and the app store milestone will offer it properly.
- Installer: the stock Debian installer, reachable from the boot menu entry
  "Install NEXORA OS". Unbranded, and there is no install icon inside the live
  session in 0.1.0.
- Security baseline: sysctl hardening file, `nexora-security-check` report.
- Build: GitHub Actions workflow that builds the ISO in a `debian:trixie` container,
  verifies its contents, uploads it as an artifact and attaches it to the `nightly`
  prerelease.

### Not included

App store, AI assistant, Developer Studio, Data Lab, NEXORA package repository,
automatic updates, installer branding, Arabic installer translation, NEXORA `.deb`
packages.

### Known issues

- Booting has not been verified in CI or on hardware yet. First-boot results are
  recorded in `docs/STATUS.md`.
- The stock Debian installer is used as-is: Debian branding, no encryption default.
- The plymouth splash is a simple script theme: mark on a dark background, no
  animated progress.
- `LANGUAGE=ar` makes untranslated applications fall back to English, which is the
  intended behaviour but shows mixed-language dialogs in some stock tools.
