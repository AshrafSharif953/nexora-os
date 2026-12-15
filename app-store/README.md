# app-store/ — the NEXORA application store

**Status: shipped in 0.6.0** (`nexora-store`, desktop entry "المتجر").

The ISO stays under the 2 GiB GitHub release limit, so the office suite and the Python
data stack are not inside it. This is where they are instead: 48 free Debian packages
and 4 one-click bundles, described in Arabic, installed with the system's own apt.

## What is in it

`catalog.json` is the whole store. Each entry is a real package from the Debian 13
`main` archive, with an Arabic name and a sentence about what it is for. The bundles
are the useful groupings: **حزمة تحليل البيانات**, **حزمة المكتب**, **حزمة العمل بالعربية**
(Arabic OCR, spell check, a Naskh font) and **حزمة المطوّر**.

Nothing in the catalog is paid, and nothing points at `contrib` or `non-free`. The
build checks every package name against the archive it is building from: a catalog
entry that names a package Debian does not have fails the build instead of shipping a
button that does nothing.

## The security model

The store runs as the user. The only root surface is `nexora-store-helper`, started
through `pkexec`:

- it accepts `install` or `remove`, and nothing else;
- every argument must be a package-shaped name (`^[a-z0-9][a-z0-9+.-]{1,60}$`) **and**
  be in the catalog, so it cannot be pointed at something else on the system;
- at most 12 packages at a time;
- `remove` refuses anything in the catalog's `protected` list (the desktop, the display
  manager, the browser, the NEXORA applications), so the store cannot be used to break
  the system it runs on;
- it never builds a shell string from what it is given: the names go to `apt-get` as
  separate arguments after `--`.

`tests/test-store.py` pushes exactly that: unknown packages, `; rm -rf /`, `$(id)`,
`../..`, `-y`, upper case, 13 packages, an unknown action, removing `xfce4-session`,
and running for real as a normal user. It never installs anything.

## Offline

The window says so when there is no network, and the install button explains why it
will not work instead of failing halfway. Browsing the catalog needs no network.
