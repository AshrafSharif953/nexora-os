# Roadmap

Milestones are cut so that each one leaves a buildable, testable image. No milestone
starts before the previous one is verified on real hardware.

## 1. Bootable base (0.1.0 "Nawah") — done, pending hardware boot test

Debian base, Arabic defaults, XFCE branded, ISO built and verified by CI.

## 2. First boot verified, installer branded (0.2.0)

- Boot the 0.1.0 ISO on the owner's laptop and record the result.
- Fix whatever that exposes (firmware, graphics, wifi firmware, plymouth handoff).
- Brand the installer: either a themed `debian-installer` or Calamares
  (`docs/adr/0005-installer.md` gets the decision and the reason).
- Add a QEMU boot smoke test to CI so "it boots" stops depending on one person.

## 3. NEXORA applications as packages (0.3.0)

- Turn `nexora-welcome` and `nexora-security-check` into `.deb` packages in
  `packages/`, served from a signed NEXORA repository.
- Ship the graphical security centre (firewall status, AppArmor, updates) as the
  first real system application.
- gettext catalogs for every NEXORA application.

## 4. Data Lab and Developer Studio (0.4.0)

Pinned Python data stack with Arabic-capable charts; a one-click developer
toolchain. Both are application work on a stable base.

## 5. App store (0.5.0)

A real store: Debian repositories plus Flatpak plus the NEXORA repository, with a
review policy before the first third-party app is listed.

## 6. AI assistant (0.6.0)

Local-first, user-configured provider, no keys in the image, Arabic-first. Last on
purpose: it depends on a stable base and a real application platform.
