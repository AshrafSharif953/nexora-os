# Release notes

## 0.2.0 "Shorouk" — developer preview (2026-12-14)

Adds the two applications the round asked for, and fixes the boot menu that 0.1.0
shipped still labelled "Live system".

### New and working

- **NEXORA Assistant** (`ai/nexora-assistant/`): a GTK3 desktop assistant with an
  Arabic interface. It talks to Ollama on `localhost:11434` when Ollama is running,
  or to any OpenAI-compatible endpoint the user configures with their own key. It
  streams replies token by token, and when no provider is reachable it says so in
  the window instead of failing quietly. Complete application, not a chat box:
  provider selection (automatic / Ollama only / cloud only), a settings dialog,
  saved conversation history in a sidebar you can reopen and delete, a context
  budget the user sets (older messages are dropped and the window says how many),
  and error handling that puts the failed message back in the input box instead of
  losing it. No model and no key ship inside the ISO. The key goes to the system keyring when
  `secret-tool` exists, otherwise to a 0600 file the settings dialog warns about.
- **NEXORA System Manager** (`system-manager/nexora-system/`): four tabs. System
  information read from the running machine, the installed package list with
  search, systemd services with start/stop/restart, and pending updates with
  "refresh package lists" and "install updates". The actions run as root through
  one small helper (`/usr/local/libexec/nexora-system-helper`) started by `pkexec`;
  the helper validates every argument and refuses anything outside its whitelist.
  The application always runs as the normal user, and all five privileged actions
  ask for confirmation in the window first, every time.
- **Boot menu branding fixed**: the 0.1.0 hook sat in a directory live-build 3 does
  not scan, so the ISO said "Live system (amd64)". It now lives in
  `config/hooks/live/9000-nexora-boot-branding.binary` (the path live-build actually
  executes), and the build fails if the label is still Debian's. Live entries, the
  menu title and the installer entries are all renamed, verified against the files
  read out of a published ISO.

### Verified this round

- The assistant's provider client against a fake Ollama and a fake OpenAI-compatible
  server: model discovery, token streaming, full-text assembly, readable errors for
  a missing model and a missing key, `probe()` returning "none" with a reason, and a
  0600 config file. 11 checks, `tests/test-assistant-client.py`.
- The system manager's data collection on the build host (system, packages,
  services, updates) and the helper's argument validation, including shell
  metacharacters, path traversal and unknown actions: 14 checks,
  `tests/test-system-manager.py`.
- The ISO contents, as before, by `scripts/verify-iso.sh`, extended to the two new
  applications and the helper.
- `bash tests/run-all.sh`: 68 checks, 0 failures. The full log, including the cases
  that must be refused, is in `docs/TESTING.md`.

### Not verified

- No GTK window has been opened by a test, so the interfaces themselves are
  unexercised.
- The privileged actions (`pkexec` + helper) have not run in a real polkit session.
  On the live image the admin password is the Debian live default, `live`.
- Booting is still untested. `docs/STATUS.md` lists every open defect from the 0.1.0
  review, including the ones this round did not fix.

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
