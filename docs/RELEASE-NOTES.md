# Release notes

## 0.7.0 "Duha" (2026-12-15)

Three things this round: make room, give the system an update path, and give the
person a way out of mixed-language windows.

### The image is smaller by a measured amount

0.6.0 had 37.6 MiB of headroom under the 2 GiB release limit, which is not enough for
the next feature. The 0.7.0 image drops four kinds of dead weight, and the build log
prints how much each one freed:

| what | why it can go |
| --- | --- |
| `/var/lib/apt/lists` and `/var/cache/apt` | package indexes and a cache apt rebuilds on the next update |
| `/usr/share/locale` except `ar` and `en` | catalogs for languages this image cannot select: only `ar_EG` and `en_US` locales are generated |
| `/usr/share/doc` and `/usr/share/man` | changelogs and man pages; the copyright files stay, because the licences require them |
| firmware for server network cards | netronome, qlogic, mellanox and friends: a desktop will never have one |

Everything a person can see stays: Firefox, the icon theme, the Arabic fonts and
catalogs, and the WiFi, GPU, audio and CPU-microcode firmware.

### تحديثات نكسورا — an update path

A new window, and a systemd timer behind it. The timer refreshes the package lists
three minutes after boot and then once a day, and records what is pending; a small
session script says so once a day with a desktop notification. The window lists the
pending packages with their current and available versions, refreshes on demand, and
installs through one pkexec helper (`refresh`, `upgrade`, nothing else). The same
window also asks the public GitHub release whether there is a newer NEXORA image and
says so with a link, because on an ISO-based system that is the other half of "update".

### Interface language, one switch

The Arabic-first setting cannot fix partial translations: a program with half an
Arabic catalog mixes Arabic and English inside the same window. The system manager now
has an interface-language switch that writes one marked block into `~/.xsessionrc` for
that account only, so the whole interface can be one language if that is what the
person prefers. It takes effect at the next login, and it says so.

## 0.6.0 "Shuruq" (2026-12-15)

The first round that adds capability instead of fixing what was already promised. The
question was what an Arabic distribution for data work is still missing, and the
answer was two applications and a set of packages the image is too small to hold.

### مختبر البيانات — NEXORA Data Lab

A workbench for the files people actually have: CSV and TSV in any delimiter, UTF-8 or
the CP1256 code page that older Arabic spreadsheets still export, JSON, SQLite, and
Excel through openpyxl. It types every column, reports count, missing, distinct, sum,
mean, median, standard deviation, min and max, groups and aggregates, runs one
read-only SQL statement over the loaded table, and draws bar, line or pie charts.

Two details are the reason it is worth having in Arabic: ١٢٠ is the number 120 and
"غير متوفر" is a missing value rather than a zero, and the charts are drawn with cairo
and shaped with Pango, so Arabic labels join up and the bars run right to left.

It also runs headless (`--stats`, `--group`, `--query`, `--chart`), which is how the
tests check it and how it can be used in a script.

### متجر نكسورا — NEXORA Store

The ISO is capped at 2 GiB by the GitHub release limit, so LibreOffice and the Python
data stack cannot be inside it. They are now one click away instead: 48 free packages
from the Debian `main` archive and four bundles (data analysis, office, Arabic work,
developer), described in Arabic, installed by the system's own apt.

The store runs as the user. Root work goes through one helper started by `pkexec`, and
that helper only accepts package names that are in the shipped catalog, at most twelve
at a time, never anything on the protected list (the desktop, the display manager, the
browser, the NEXORA applications). The build checks every catalog name against the
archive it builds from, so a typo fails the build rather than shipping a dead button.

### Smaller things

The image now carries `python3-cairo` and `python3-gi-cairo` (the charts) and
`python3-openpyxl` (Excel files open without installing anything). Both applications
have desktop entries, launchers on the desktop, and file-manager integration for CSV,
JSON and XLSX.

## 0.5.1 "Fajr" (2026-12-15)

A correction to 0.5.0, which shipped with the wallpaper claim above and did not keep it.

### The wallpaper really applies now

Two faults, both confirmed by reading the source and then by the evidence from a real
install:

- xfconf reads a per-channel file only when the file is named after the channel. The
  profile shipped as `xfdesktop.xml`, so it was never read at all. It is now
  `xfce4-desktop.xml`, in `/etc/skel` and in `/etc/xdg`.
- `nexora-set-wallpaper` set the backdrop properties it found, and a fresh profile has none
  of them, so it did nothing. It now asks the session for its outputs (xrandr plus any name
  the channel already knows) and creates `last-image` and `image-style` itself, for workspace
  0 to 3, in both the xfdesktop 4.18+ layout and the 4.16 one, then reloads and writes what
  it did to `~/.cache/nexora-wallpaper.log`.

The install test prints that log and the live xfconf property list over the serial console,
so the artifact says which properties the installed system actually holds. The screenshot
from run 49544098419 shows the NEXORA wallpaper on the desktop. `verify-iso.sh` now fails if
either config file is missing or misnamed.

### Also

A stray scratch script that had been committed by accident is gone from the repository.

## 0.5.0 "Fajr" — developer preview (2026-12-15)

This round closes the defects that had been on the status page since 0.1.0, each one
verified by looking at the screen rather than at the files.

### The boot splash is on screen

plymouth has been in the image since 0.1.0 and had never been seen: it skips its graphical
splash whenever a serial console is on the command line, and the live entry has had
`console=ttyS0` since the boot test was added. The live command line now carries
`plymouth.ignore-serial-consoles`, and the boot test screenshots every five seconds for the
first minute, so the artifact holds the splash itself: the NEXORA mark on a dark background.

### Windows have NEXORA frames

xfwm4 was running the stock "Default" theme because the image shipped no theme assets. It
now ships a flat dark xfwm4 theme (`themes/nexora-theme/xfwm4/`, with `generate-assets.py`
so the palette is reproducible), the XFCE profile points at it, and the install test opens a
terminal on the installed desktop so the titlebar is in the evidence: dark, Arabic menu
order, centered title.

### The desktop keeps its wallpaper

The installed desktop came up with the stock XFCE mouse wallpaper. The xfconf profile points
at the right file, but xfdesktop names its properties after the monitors it finds, so the
setting landed nowhere. `nexora-set-wallpaper` runs at login, asks xfdesktop which properties
exist, and sets those.

### The medium says what it is

`.disk/info` said "Debian GNU/Linux" on every NEXORA image. It now carries the build's own
version and codename, and the build refuses to produce an ISO whose `.disk/info` does not
start with "NEXORA OS".

### Also in this release

Desktop launchers for the Security Centre and the System Manager, in Arabic, next to the
Welcome icon.

### Tests

`bash tests/run-all.sh`: **142 checks, 0 failures**, plus the new assertions for the xfwm4
theme, the wallpaper helper and `.disk/info`. The install test in CI installs the ISO
unattended in QEMU and boots what it installed: install completed, installed system boots,
login on the installed system — all three PASS.

### Still not true

The boot and install tests run in QEMU on a CI runner, not on the user's hardware. The
firewall action in the Security Centre has not run in a real polkit session. `LANGUAGE=ar`
still makes untranslated applications fall back to English, so some stock dialogs mix
languages.

## 0.4.0 "Fajr" — developer preview (2026-12-15)

### The Security Centre is a real application now

`cybersecurity/nexora-security/` is a GTK3 application with four tabs, and it reads
everything from the machine it runs on:

- **Overview** — the firewall (state and the evidence it was decided from), pending
  updates with the age of the package lists, and whether any disk is LUKS-encrypted.
- **Network** — every listening socket, with protocol, address and port.
- **Accounts** — human accounts with their uid and sudo membership, and the login record.
- **Actions** — the one thing it can change: turn the host firewall on or off.

A check that cannot be answered says why (`no firewall tool installed`, `login record
unavailable: wtmp has no readable login records`) instead of showing a guess. Nothing in
the application writes to the system except through
`pkexec /usr/local/libexec/nexora-security-helper firewall-enable|firewall-disable`, which
validates its arguments and refuses everything else. The window asks for confirmation
before every action, every time, and the helper asks again through polkit. `ufw` now ships
in the image so that action has something real to switch. There is no offensive tooling in
this release and the tests assert that.

### The installer, from the evidence of the last run

The 0.3.0 boot test left a precise defect: the graphical installer fell back to text
(`Framebuffer not available; disabling graphical frontend`) and its first screen was the
language list in English. The cause is the console order in the install entries. `/dev/console`
is the *last* `console=` on the command line, and debian-installer picks its front end from
that console; with the serial console last it chose the serial line and dropped the
framebuffer. The install entries now read `console=ttyS0,115200 console=tty0`, so the
installer draws on the framebuffer while kernel messages still reach the serial log. The
live entry keeps the other order on purpose, because the boot test reads its markers from
the serial console.

The preseed also writes `NEXORA-PRESEED-LOADED` to the serial line when it is read, so the
boot test reports whether the installer really loaded it rather than inferring it from the
file being present in the initrd.

### Tests

`bash tests/run-all.sh`: **139 checks, 0 failures**. New: `tests/test-security-centre.py`,
45 checks covering the six read-only checks against the real host, the confirmation policy,
and the helper's refusal of ten malformed commands.

### Still not true

The boot test is QEMU on a CI runner, not the user's hardware. The firewall action has not
run in a real polkit session. The plymouth splash is still unseen, the xfwm4 decorations
are still the stock theme, and `.disk/info` still says Debian. `docs/STATUS.md` lists every
open defect.

## 0.3.0 "Nur" — developer preview (2026-12-14)

This release is about proving the image boots instead of assuming it does, and about
putting NEXORA's identity on the installer that ships inside it.

### Booting is now a test, not a claim

- **The ISO is booted in QEMU on every build.** A `boot-test` job boots the finished
  image: it waits for the boot menu, presses Enter on the default entry, and looks for
  kernel output and then userspace on the serial console within a 20 minute budget. It
  then boots the installer entry and screenshots what the installer draws. The screenshots
  and the last 100 lines of each serial log are uploaded as the
  `nexora-os-boot-evidence` artifact and attached to this release next to the ISO.
- **The boot test does not gate the release, and that is deliberate.** Publishing depends
  on the build and on `verify-iso.sh`. The runner has no `/dev/kvm`, so the guest is fully
  emulated; the test's job is to produce evidence and to record it in `docs/STATUS.md`, not
  to decide whether a content-verified image ships. The first attempt (run 8) showed why
  that distinction matters: the image booted fine and reached the NEXORA menu, and the test
  was the part that failed, because nothing pressed Enter on a menu with no timeout.
- The live command line and the installer entries now carry
  `console=tty0 console=ttyS0,115200`, so the boot is watchable from outside the VM.
  KVM is used when the runner exposes `/dev/kvm`; otherwise QEMU runs fully emulated
  and the log says so.

### The installer speaks NEXORA

- **The installer's banner is ours.** `scripts/brand-installer.py` rewrites the
  graphical installer's initrd in place, replacing
  `usr/share/graphics/logo_debian.png` and its dark variant with a NEXORA banner. It
  rewrites the `newc` cpio directly, so the build needs no `cpio` binary, and the build
  fails if the rewrite does not apply. The text installer's initrd has no banner image,
  so it is left untouched rather than treated as a failure.
- **The installer starts in Arabic.** `installer/nexora-preseed.cfg` is injected inside the
  installer's initrd and referenced from every install entry as `preseed/file=/preseed.cfg`:
  `ar_EG.UTF-8`, Arabic language, the Egyptian `eg` keyboard, Africa/Cairo, and no preseeded
  password (the installer still asks the user to create one). It has to be inside the
  initrd: d-i reads that parameter before it mounts the CD, so a preseed sitting on the ISO
  root is never read, which is why the first attempt opened on "Select a language" in
  English while the NEXORA banner was already correct.
- **Why branding Debian's installer instead of Calamares:** `docs/adr/0006`. The image
  has about 42 MB of headroom under GitHub's 2 GiB release limit; Calamares plus its Qt
  and KPMcore dependencies does not fit, and swapping the installer would replace the
  one part of the system that is known to work. Branding keeps the tested installer and
  changes what the user sees.

### Also in this release

- `scripts/build-iso.sh` fails the build if the installer initrd does not carry the
  banner, or if the install entries do not reference the preseed.
- `installer/README.md` documents what the preseed sets, what it deliberately does not,
  and how to test the branding without building an ISO.

### Tests

`bash tests/run-all.sh`: **94 checks, 0 failures**. New:
`tests/test-installer-branding.py`, 21 checks, and two new checks in `test-boot-branding.sh` covering the initrd rewrite (including
that the archive still parses and other files are untouched) and the preseed wiring in
both menu trees.

### Still not true

The boot test is QEMU on a CI runner, not the user's hardware. The plymouth splash is
still unseen, the xfwm4 window decorations are still the stock theme, `.disk/info` still
says Debian, and the installer's Arabic text is Debian's own translation rather than
NEXORA's copy. `docs/STATUS.md` lists every open defect.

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
