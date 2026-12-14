# core/ — the Debian base

`core/live-build/` is the `live-build` configuration that turns Debian 13 (trixie)
into NEXORA OS. It is the only place where the base system is defined.

```
core/live-build/
├── auto/config                     # lb config arguments (distribution, ISO, boot, locale)
└── config/
    ├── package-lists/              # *.list.chroot package sets
    ├── hooks/live/                 # run inside the chroot: locale, keyboard, branding
    ├── binary_local-hooks/         # run on the host: boot menu labels
    └── includes.chroot/            # files copied verbatim into the live filesystem
```

The build copies this tree into `build/`, stages the branding from `themes/`,
`system-manager/` and `cybersecurity/` on top of it (`scripts/stage-branding.sh`),
then runs `lb config && lb build`. Nothing in `build/` is committed.

Package lists are plain text, one Debian package name per line, comments allowed.
Every name in them was checked against the Debian 13 archive before being added;
a typo fails the build loudly at the `apt` stage.
