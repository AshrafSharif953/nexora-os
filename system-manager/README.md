# system-manager/ — NEXORA system applications

## nexora-welcome (works)

A GTK3 application that reads the running system and shows: distribution, Debian
base, kernel, architecture, desktop, locale, keyboard layout, timezone, memory and
free disk, with buttons to the documentation, the status file, the issue tracker
and the security check. Arabic UI when the locale is Arabic, English otherwise.

Nothing on its screen is hardcoded except the strings; every value is read from
`/etc/os-release`, `/proc`, `/etc/default/keyboard` at start-up.

Installed to `/usr/local/bin/nexora-welcome`, with a menu entry and a desktop icon.

## Not started

A real system manager (updates, drivers, users, services) does not exist yet.
This directory will hold it once the base system is verified on hardware.
