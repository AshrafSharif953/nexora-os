#!/bin/bash
# Verify a built ISO actually contains what NEXORA promises.
#   usage: scripts/verify-iso.sh <iso> [filesystem.squashfs]
# Needs squashfs-tools (unsquashfs) for the content checks.
set -euo pipefail

ISO="${1:?usage: verify-iso.sh <iso> [filesystem.squashfs]}"
SQ="${2:-}"

[ -f "$ISO" ] || { echo "FAIL: ISO not found: $ISO"; exit 1; }
size=$(stat -c%s "$ISO")
echo "iso:        $ISO"
echo "size:       $size bytes ($(numfmt --to=iec "$size" 2>/dev/null || echo "$size"))"
echo "sha256:     $(sha256sum "$ISO" | cut -d' ' -f1)"

if [ "$size" -ge 2147483648 ]; then
    echo "WARN: ISO is at or over 2 GiB, the nightly release upload will be rejected"
fi

if [ "$size" -lt 300000000 ]; then
    echo "FAIL: ISO is smaller than 300 MB, the build is broken"
    exit 1
fi

if [ -z "$SQ" ] || [ ! -f "$SQ" ]; then
    echo "SKIP: filesystem.squashfs not given or not found, content checks skipped"
    exit 0
fi

fail=0
has_file() {
    if unsquashfs -ll "$SQ" "$1" >/dev/null 2>&1; then
        echo "ok:   file $1"
    else
        echo "FAIL: missing file $1"
        fail=1
    fi
}
has_text() {
    if unsquashfs -cat "$SQ" "$1" 2>/dev/null | grep -q -- "$2"; then
        echo "ok:   $1 contains '$2'"
    else
        echo "FAIL: $1 does not contain '$2'"
        fail=1
    fi
}

has_text etc/os-release 'ID=nexora'
has_text etc/os-release 'NAME="NEXORA OS"'
has_text etc/debian_version '.'
has_text etc/locale.gen 'ar_EG.UTF-8'
has_text etc/default/keyboard 'eg'
has_text etc/default/locale 'ar_EG.UTF-8'
has_text etc/lightdm/lightdm-gtk-greeter.conf 'nexora-wallpaper.png'
has_text etc/plymouth/plymouthd.conf 'Theme=nexora'
has_text usr/share/themes/Nexora-Dark/gtk-3.0/gtk.css 'Nexora'
has_file usr/share/backgrounds/nexora/nexora-wallpaper.png
has_file usr/share/pixmaps/nexora/nexora-logo.svg
has_file usr/share/plymouth/themes/nexora/nexora.plymouth
has_file usr/local/bin/nexora-welcome
has_file usr/local/bin/nexora-security-check
has_file usr/local/bin/nexora-assistant
has_file usr/local/bin/nexora-system
has_file usr/local/libexec/nexora-system-helper
has_file usr/share/applications/nexora-system.desktop
has_file usr/local/bin/nexora-security
has_file usr/local/libexec/nexora-security-helper
has_file usr/share/applications/nexora-security.desktop
has_file usr/share/themes/Nexora-Dark/xfwm4/themerc
# xfconf only reads a per-channel file whose name matches the channel, so the desktop
# wallpaper config has to be called xfce4-desktop.xml; xfdesktop.xml is silently ignored
has_text etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml 'nexora-wallpaper.png'
has_text etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml 'nexora-wallpaper.png'
has_file usr/local/bin/nexora-updates
has_file usr/local/libexec/nexora-updates-helper
has_file usr/local/bin/nexora-updates-notify
has_file usr/share/applications/nexora-updates.desktop
has_file usr/lib/systemd/system/nexora-apt-refresh.timer
has_file etc/systemd/system/timers.target.wants/nexora-apt-refresh.timer
has_file usr/local/bin/nexora-datalab
has_file usr/share/applications/nexora-datalab.desktop
has_file usr/share/nexora/datalab/samples/مبيعات.csv
has_file usr/local/bin/nexora-store
has_file usr/local/libexec/nexora-store-helper
has_file usr/share/nexora/store/catalog.json
has_text usr/share/nexora/store/catalog.json 'python3-pandas'
has_file usr/bin/python3
has_file usr/local/bin/nexora-set-wallpaper
has_file etc/xdg/autostart/nexora-set-wallpaper.desktop
has_file usr/share/plymouth/themes/nexora/logo.png
has_file usr/bin/firefox-esr
has_file usr/bin/xfce4-session

if [ "$fail" -ne 0 ]; then
    echo "verify-iso: FAILED"
    exit 1
fi
echo "verify-iso: OK"
