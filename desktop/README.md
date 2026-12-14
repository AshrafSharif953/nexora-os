# desktop/ — the NEXORA desktop session

NEXORA ships **XFCE 4.20** from Debian trixie and brands it. There is no desktop
environment code in this repository, and this file exists so that is never
ambiguous (see `docs/adr/0002-desktop-environment.md`).

The session configuration lives in
`core/live-build/config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/`:

| file | what it sets |
| --- | --- |
| `xsettings.xml` | GTK theme `Nexora-Dark`, Papirus-Dark icons, Noto Sans Arabic UI font |
| `xfce4-panel.xml` | one bottom panel: Whisker menu with the NEXORA mark, browser/files/terminal launchers, task list, tray, Arabic date clock, logout |
| `xfdesktop.xml` | NEXORA wallpaper, dark desktop colour |
| `xfwm4.xml` | centred Arabic title font, window buttons on the right for RTL |

Login screen: `/etc/lightdm/lightdm-gtk-greeter.conf` (wallpaper, theme, Arabic font).

Everything above is copied into `/etc/skel`, so the live user and any user
created later get the same desktop on first login.
