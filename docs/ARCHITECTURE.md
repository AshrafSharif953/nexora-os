# Architecture

NEXORA OS is a **remix**, not a new operating system. Three layers, in order of
how much of the result they own:

```
┌──────────────────────────────────────────────────────────────┐
│ NEXORA identity                                              │
│   name, logo, wallpaper, GTK theme, lightdm greeter,         │
│   plymouth splash, boot menu labels, Arabic defaults         │
│   → themes/, includes.chroot/, hooks/                        │
├──────────────────────────────────────────────────────────────┤
│ NEXORA applications                                          │
│   nexora-welcome, nexora-security-check,                     │
│   nexora-assistant (Ollama / your own cloud key),            │
│   nexora-system (info, packages, services, updates)          │
│   → system-manager/, cybersecurity/, ai/                     │
├──────────────────────────────────────────────────────────────┤
│ Debian 13 (trixie) + XFCE 4.20                               │
│   packages, kernel, init, display manager, desktop           │
│   → core/live-build/config/package-lists/                    │
└──────────────────────────────────────────────────────────────┘
```

## Build pipeline

```
core/live-build/            themes/, system-manager/, cybersecurity/
        │                              │
        └──────────┬───────────────────┘
                   ▼
        scripts/stage-branding.sh
                   ▼
              build/  (throwaway)
        lb config → lb build
                   ▼
        dist/nexora-os-<ver>-amd64.iso
                   ▼
        scripts/verify-iso.sh  (opens the squashfs and checks contents)
                   ▼
        GitHub Actions artifact + nightly release
```

Nothing in `build/` is committed. The repository is the source; the ISO is a
product of it. That is what makes "reproducible from source" more than a slogan:
delete `build/` and `dist/`, run one script, get the same ISO back (modulo
upstream package updates, which is why the base is pinned to a Debian release and
not to `sid`).

## Where each decision is recorded

| Decision | Record |
| --- | --- |
| Debian 13 trixie as the base | `docs/adr/0001-base-distribution.md` |
| XFCE instead of GNOME/KDE/from scratch | `docs/adr/0002-desktop-environment.md` |
| live-build, built inside a container on Actions | `docs/adr/0003-build-system.md` |
| branding applied through includes + hooks, not a fork | `docs/adr/0004-branding-strategy.md` |
| stock Debian installer in 0.1.0 | `docs/adr/0005-installer.md` |

## Arabic-first, mechanically

Arabic is not a translation layer added at the end; it is the default state of
the image:

- the live boot command line sets `locales=ar_EG.UTF-8,en_US.UTF-8`,
  `keyboard-layouts=eg,us`, `timezone=Africa/Cairo`;
- the chroot hook writes `/etc/default/locale`, `/etc/locale.gen` and
  `/etc/default/keyboard` so the setting survives beyond the live session;
- the desktop files in `/etc/skel` use an Arabic-capable UI font and an RTL window
  button layout;
- every NEXORA application carries Arabic strings as its primary language.

## What is deliberately absent

A desktop environment written from scratch, a package manager, a kernel, an init
system, a store back end. Reimplementing those is how distributions die before
they boot. NEXORA's bet is that identity, defaults and applications are where a
small team can produce something people actually want, on top of a base that is
maintained by people who do that full time.
