# installer/ — installing NEXORA OS

**What ships today:** the ISO carries the stock **Debian installer** (live installer
mode, `--debian-installer live`) with NEXORA's identity on top of it. At boot, the menu
reads "Install NEXORA OS"; choosing it starts the installer, which installs the live
system to disk.

There is **no install icon inside the live session**. Debian no longer ships an
in-session installer launcher package, and a button that opens nothing would be exactly
the kind of mockup this project refuses to ship.

## What is NEXORA's in the installer

| Piece | How |
| --- | --- |
| Boot menu entries | `config/hooks/live/9000-nexora-boot-branding.binary` renames them in isolinux and GRUB |
| Banner at the top of every screen | `scripts/brand-installer.py` replaces `usr/share/graphics/logo_debian.png` (and its dark variant) inside both installer initrds with `themes/nexora-installer/nexora-banner.png` |
| Language, keyboard, timezone | `installer/nexora-preseed.cfg` is copied onto the ISO and referenced from the install entries: Arabic, `eg` keyboard, Africa/Cairo |
| Serial console on the install entries | so the CI boot test can watch the installer boot |

Everything else is Debian's: the question flow, partitioning, the bootloader install,
and the wording of the screens. See `docs/adr/0006-installer-branding.md` for why this
route was chosen over Calamares.

## Honest limitations

- The installer's text still says "Debian Installer"; only the banner, the menu labels
  and the language are NEXORA's.
- Colours and fonts are Debian's.
- Installing means rebooting and picking the install entry, not clicking an icon in the
  running live session.
- The preseed deliberately does **not** answer the questions that belong to the person
  installing: disk, user name, password, hostname. It also does not enable disk
  encryption.

## Verifying it

- `tests/test-installer-branding.py` builds a synthetic installer initrd, runs the real
  hook, and checks the banner is replaced, the archive stays valid, and the preseed is
  wired in.
- `scripts/build-iso.sh` refuses to produce an ISO whose graphical installer initrd
  does not carry the NEXORA banner, or whose install entries do not reference the
  preseed.
- The CI boot test boots the installer entry in QEMU and screenshots it.
