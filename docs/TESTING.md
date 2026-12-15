# Testing

Everything below was actually run on 2026-12-15 in the NEXORA build environment
(Debian 13 toolchain for the ISO, the development host for the Python and shell
tests). Nothing in this file is a plan; results are what the commands printed.

```bash
bash tests/run-all.sh
```

Last run: **249 checks, 0 failures, exit 0.**

| test | what it proves | result |
| --- | --- | --- |
| `tests/check-repo.sh` | the repository still has the structure the project promises, every script parses, every hook is executable, package lists are named `*.list.chroot` | OK |
| `tests/test-config.sh` | every XFCE/lightdm XML file parses, every `.desktop` has `Type`/`Name`/`Exec`, every branding asset the configs reference exists | OK |
| `tests/test-apps.sh` | both original applications compile, and `nexora-security-check` produces a real report on the host (exit 0 or 1, never a traceback) | OK |
| `tests/test-boot-branding.sh` | the binary-stage hook rewrites the real menu files live-build generates (live entries, menu title, and the installer entries in both GRUB and isolinux), fails when it changes nothing, works from either working directory, and errors when there is no tree | OK, 14 checks |
| `tests/test-assistant-client.py` | the assistant's provider client and its history/context layer, against a fake Ollama and a fake OpenAI-compatible server | OK, 23 checks |
| `tests/test-system-manager.py` | the system manager's data collection on the real host, its privilege policy, and the privileged helper's argument validation | OK, 25 checks |
| `tests/test-installer-branding.py` | the installer initrd is rewritten in place and stays a valid archive, the banner really is NEXORA's, and the preseed reaches both menu trees | OK, 21 checks |
| `tests/test-security-centre.py` | every security check answers from the real system or says why it cannot, and the privileged helper refuses everything outside its one command | OK, 45 checks |
| `tests/test-datalab.py` | Arabic-Indic digits and the Arabic decimal separator parse as numbers, CP1256 files decode, delimiters are sniffed, column kinds and statistics are right, missing cells are counted and not treated as zero, grouping matches, SQL agrees with Python and refuses every write, and all three chart formats are written | OK, 46 checks |
| `tests/test-updates.py` | `apt list --upgradable` is parsed correctly, versions compare numerically, the state file is written and read back, the updater's root helper accepts only `refresh` and `upgrade` and refuses everything else, and the interface-language switch rewrites one marked block in `~/.xsessionrc` instead of growing it | OK, 30 checks |
| `tests/test-store.py` | the catalog validates (Arabic names and descriptions, real categories, bundles that only install catalog entries), and the root helper refuses unknown packages, shell syntax, option injection, more than 12 packages, unknown actions, removing the desktop, and running as a normal user | OK, 29 checks |

## What each test actually does

### `test-boot-branding.sh` (14 checks)

Builds a throwaway tree with the exact file shapes live-build writes
(`isolinux/live.cfg` with `menu label ^Live system (amd64)`, `isolinux/menu.cfg`
with `menu title Boot menu`, `boot/grub/grub.cfg` with `menuentry "Live system
(amd64)"`, and the installer entries `menuentry 'Start installer'` in
`boot/grub/install_start.cfg` plus `menu label Start ^installer` in
`isolinux/install.cfg`), then runs the hook the way live-build does (working
directory `binary/`, hook called from the parent) and asserts the labels changed. It also
asserts a second run fails instead of passing silently, that the hook works from
the build root, and that a missing tree is an error.

This test exists because the hook silently did nothing in 0.1.0 and the ISO
shipped Debian menu labels. A silent no-op is now a failing test and a failing
build.

### `test-assistant-client.py` (23 checks)

Starts a real HTTP server in-process that behaves like Ollama (`/api/tags`,
`/api/chat` with NDJSON streaming) and like an OpenAI-compatible endpoint
(`/v1/chat/completions` with SSE), then drives the application's own functions:

- model discovery returns the installed model;
- chat streams token by token and assembles the full reply;
- asking for a model that does not exist raises `ProviderError` with a message
  that names the model, not a traceback;
- a cloud request without a key raises `ProviderError` instead of sending;
- `probe()` with nothing running returns `none` **and a reason**;
- `probe()` with the fake Ollama running returns `ollama`;
- the config file is written 0600;
- history: save, list (newest first, titled from the first user message), load,
  delete, and chat files are 0600;
- context trimming: drops older messages, keeps the system prompt, keeps the newest
  message, respects the budget, and still keeps the last message when it alone is
  over budget.

### `test-system-manager.py` (25 checks)

- `nexora-system.py --self-test` prints the five data sections (system, packages,
  services, updates, privileges) with real values from the host, including a
  package count above 10 and a distro name;
- the privilege policy: `requires_confirmation()` is true for `update-lists`,
  `upgrade`, `service start`, `service stop` and `service restart`;
- `helper_argv()` returns a list starting with `pkexec`, carrying the helper path
  and the arguments separately, with no shell metacharacters;
- the helper accepts the four valid command shapes and refuses ten invalid ones:
  no arguments, extra arguments, an unknown command, a missing unit, an unknown
  action, `cups.service; rm -rf /`, `$(id).service`, `cups` (no suffix),
  `../../etc/passwd`, and `upgrade --force`;
- the helper refuses to act as a non-root user (exit 3).

### `test-installer-branding.py` (21 checks)

Builds a small installer initrd in the real `newc` format, with the two banner
entries the Debian installer ships (`usr/share/graphics/logo_debian.png` and
`logo_debian_dark.png`), then runs the actual binary hook against a fixture binary
tree the way live-build does:

- `scripts/brand-installer.py --list` finds both banner entries;
- a replacement reports two images, changes the initrd size, and the banner entries
  then hold our PNG byte for byte;
- the rewritten archive still parses and every other file is untouched (the failure
  mode that matters: a corrupt initrd means the installer does not start at all);
- the hook exits 0, replaced the banner inside the initrd it found, and copied
  `nexora-preseed.cfg` onto the ISO root;
- the preseed is injected inside the initrd itself, not only copied onto the ISO
  root: d-i reads `preseed/file=` before it mounts the CD, so the root copy alone is
  never read (run 9's installer screenshot showed exactly that);
- the isolinux and GRUB install entries both reference the preseed, and keep
  `console=tty0 console=ttyS0,115200` so the boot test can watch them;
- the preseed is well formed and sets language, locale, keyboard and time zone,
  and does **not** preseed a password;
- an initrd that carries no banner at all (the text installer's) is left byte-for-byte
  untouched and does not fail the hook.

### `test-security-centre.py` (45 checks)

Runs the Security Centre's own functions against the machine the test runs on, then
attacks its privileged helper:

- `--self-test` runs with no display and no GTK, and prints all six sections;
- the firewall state is one of `active` / `inactive` / `unknown` and always carries the
  evidence line it was decided from (`ufw: ENABLED=no, service inactive`, or the nftables
  rule count);
- updates returns an integer count or an explicit `None`, and reports the age of the
  package lists;
- encryption counts real `crypto_LUKS` devices from `lsblk` and says so when there are
  none instead of pretending;
- every open-port entry has a protocol and a numeric port;
- the account list includes the user running the test, with uid and sudo membership;
- the login record is either entries or a stated reason;
- `snapshot()` carries exactly the six sections;
- `requires_confirmation()` is true for both firewall actions, false for no action and
  false for an unknown one;
- `helper_argv()` starts with `pkexec`, keeps the helper path and each argument separate,
  and contains no shell metacharacter;
- the helper accepts its two commands and refuses ten others: no arguments, an extra
  argument, `firewall-enable now`, `ufw enable`, `firewall-enable; rm -rf /`, `$(id)`,
  `../../etc/passwd`, `install nmap`, `firewall-disable --force`, and `FIREWALL-ENABLE`;
- the helper refuses to act as a non-root user (exit 3);
- the application source references no offensive tooling.

## The boot test (CI)

`scripts/ci-boot-test.sh` runs as its own job, **not** between the build and the publish:
publishing depends on the build and on `verify-iso.sh`, and the boot job runs with
`continue-on-error` so a slow or unhappy runner cannot withhold an image that passed every
content check. Its result is recorded in `docs/STATUS.md`.

Two runs, each bounded:

1. **Live boot.** Waits for the boot menu to appear on the QEMU framebuffer (that alone
   proves the ISO booted through the firmware), screenshots it, then presses Enter to boot
   the default entry, the way a person would. The isolinux menu has no timeout, which is
   how Debian's live images behave; run 8's screenshot shows the menu waiting with "Press
   ENTER to boot", which is exactly why the first attempt sat there for forty minutes.
   It then looks for kernel output on the serial console (`Linux version`) and, after that,
   for userspace (`Freeing unused kernel`, `systemd[1]`, `Reached target`, ...), with a
   600 s budget for each. It does not wait for a desktop session.
2. **Installer.** Presses Down Down Enter to choose "Install NEXORA OS", requires the boot
   menu to be replaced by something else, and screenshots what the installer draws.

The job needs no ffmpeg: the script converts QEMU's PPM screendumps to PNG itself. It always
saves the last 100 lines of each serial log into the artifact, so a failure is read off the
log instead of guessed at, and for the installer run it prints two explicit verdicts:
whether the `NEXORA-PRESEED-LOADED` marker reached the serial console (so the preseed was
really read), and whether debian-installer complained about a missing framebuffer (so the
frontend that ran is known from the log, not assumed).

## The install test (CI)

`scripts/ci-install-test.sh` answers the question the boot test cannot: does the installer
produce a system that starts? It runs in two phases, both in QEMU with a real virtio disk.

1. **Install.** Boots the ISO, waits for the menu, and jumps straight to the unattended
   entry by typing its label (`nexora-auto`) at the isolinux prompt, so nothing depends on
   menu order. debian-installer then runs with no keyboard from
   `installer/nexora-preseed-auto.cfg`, and the script screenshots the screen every 20
   seconds, which is why the artifact holds the real sequence of installer screens. It
   stops when the profile's `late_command` writes `NEXORA-INSTALL-COMPLETE` to the serial
   line. (It used to wait for debian-installer's "Installation complete" text, which no
   longer reaches the serial console now that the installer is graphical and runs on
   `console=tty0`.)
2. **Boot what was installed.** Detaches the CD, boots the disk, and drives the installed
   system over a serial socket: it waits for `login:`, sends the account the profile
   created (`nexora`), waits for the shell prompt, and records what the installed system
   reports about itself in `installed-session.txt`. Typing with the emulated keyboard would
   go to the guest's screen, not to the serial getty.

It reports three separate verdicts: install completed, installed system boots, and login on
the installed system. Like the boot test it runs with `continue-on-error`, and its result is
recorded in `docs/STATUS.md` rather than blocking an image that passed every content check.

## Build-time verification (CI)

`scripts/verify-iso.sh` runs inside every build, after the ISO is produced. It
opens `filesystem.squashfs` from the image and asserts:

- `etc/os-release` says `ID=nexora` and `NAME="NEXORA OS"`; `etc/debian_version`
  exists (the Debian base is really there);
- `ar_EG.UTF-8` is generated and set as the default locale; the keyboard layout is
  `eg`; the timezone is Africa/Cairo;
- the lightdm greeter points at the NEXORA wallpaper and the plymouth theme is
  `nexora`;
- the `Nexora-Dark` GTK theme, the wallpaper, the logo and the plymouth theme file
  exist;
- `nexora-welcome`, `nexora-security-check`, `nexora-assistant`, `nexora-system`
  and `/usr/local/libexec/nexora-system-helper` are inside the image;
- `firefox-esr` and `xfce4-session` are installed;
- the ISO is at least 300 MB and warns if it reaches the 2 GiB release limit.

`scripts/build-iso.sh` additionally refuses to produce an ISO when:

- the boot menu still has no `NEXORA OS` label in `isolinux/live.cfg` (the check
  that caught the second wrong hook path);
- installer mode is `live` but `build/binary/install` is missing;
- the ISO reaches 2 GiB, which GitHub would reject as a release asset.

## What is not tested, and why

| not tested | why | consequence |
| --- | --- | --- |
| Booting on real hardware | CI boots the ISO in QEMU, which is not the user's machine | a VM reaches the desktop and the installer; the user's first real boot is still his |
| Any GTK window | there is no display and no test harness for the interfaces | the data, client and policy layers are tested; the widgets are not |
| `pkexec` end to end | needs a polkit session with a user | the helper's logic and the app's policy are tested; the privileged round trip is not |
| The plymouth splash on a screen | needs a real boot | the theme files are in the image, unverified visually |
| The panel layout in a session | needs a real login | the boot screenshot shows it renders in the VM; no test drives it |

## Errors found in this round, and how

1. **The installer banner rewrite initially produced a broken archive.** The first
   version of `scripts/brand-installer.py` rebuilt the cpio and dropped the archive
   trailer, so `gzip -t` still passed but the initrd would not unpack. It was found by
   running the script against the real installer initrd extracted from the 0.2.0 ISO
   (66,681,128 bytes, 3,452 files) and listing the result, then fixed by copying the
   original tail verbatim. The test now asserts the rewritten archive still parses.
2. **The 0.2.0 build failed at the boot-menu guard.** The hook had been moved to
   `config/hooks/binary/*.hook.binary`, which live-build also does not scan. Reading
   `scripts/build/binary_hooks` from the live-build source showed the real rule:
   `config/hooks/{normal,live}/*.binary`, executed with the working directory set to
   `binary/`. The hook was moved there, rewritten for that working directory, and
   covered by `test-boot-branding.sh`. The guard did its job: the build failed
   instead of shipping a second unbranded ISO.
3. **The 0.1.0 defect itself** was found by downloading the published ISO and
   reading `isolinux/live.cfg` and `boot/grub/grub.cfg` out of it, not by reading
   the repository. That is why `docs/STATUS.md` now records how each claim was
   checked.
