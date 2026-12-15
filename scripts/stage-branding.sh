#!/bin/bash
# Copy NEXORA branding, applications and theme from their source directories
# into the live-build chroot includes tree of a build directory.
#
#   usage: scripts/stage-branding.sh <build-dir>
#
# Sources of truth:
#   themes/            -> /usr/share/themes, /usr/share/backgrounds, /usr/share/pixmaps, plymouth
#   system-manager/    -> /usr/local/bin + /usr/share/applications
#   cybersecurity/     -> /usr/local/bin
set -euo pipefail

BUILD="${1:-build}"
SRC="$(cd "$(dirname "$0")/.." && pwd)"
INC="$SRC/$BUILD/config/includes.chroot"
VER="${NEXORA_VERSION:-0.7.0}"
CODENAME="${NEXORA_CODENAME:-duha}"
INSTALLER="${NEXORA_INSTALLER:-live}"

[ -d "$SRC/$BUILD/config" ] || { echo "stage-branding: $BUILD/config not found (run build-iso.sh)"; exit 1; }

mkdir -p \
    "$INC/etc" \
    "$INC/usr/local/bin" \
    "$INC/usr/local/libexec" \
    "$INC/usr/share/applications" \
    "$INC/usr/share/themes/Nexora-Dark" \
    "$INC/usr/share/backgrounds/nexora" \
    "$INC/usr/share/pixmaps/nexora" \
    "$INC/usr/share/plymouth/themes/nexora" \
    "$INC/usr/share/nexora" \
    "$INC/etc/xdg/autostart"

# ---- os-release (version is substituted here so the hook needs no environment) ----
cat > "$INC/etc/os-release" <<OSR
NAME="NEXORA OS"
PRETTY_NAME="NEXORA OS ${VER} (${CODENAME})"
ID=nexora
ID_LIKE=debian
VERSION_ID="${VER}"
VERSION="${VER} (${CODENAME})"
VERSION_CODENAME=${CODENAME}
DEBIAN_CODENAME=trixie
HOME_URL="https://github.com/AshrafSharif953/nexora-os"
DOCUMENTATION_URL="https://github.com/AshrafSharif953/nexora-os/blob/main/docs"
SUPPORT_URL="https://github.com/AshrafSharif953/nexora-os/issues"
BUG_REPORT_URL="https://github.com/AshrafSharif953/nexora-os/issues"
ANSI_COLOR="0;36"
LOGO=nexora-logo
OSR
# /etc/issue is what the login prompt shows. It used to be a static file that still said
# "0.1 (nawah)" on every release, which is exactly the kind of thing a person sees first.
cat > "$INC/etc/issue" <<ISSUE
  NEXORA OS ${VER} (${CODENAME})  \\n  \\l
ISSUE
cp "$INC/etc/issue" "$INC/etc/issue.net"

cat > "$INC/etc/nexora-release" <<NR
NEXORA_VERSION=${VER}
NEXORA_CODENAME=${CODENAME}
NEXORA_BASE=Debian 13 (trixie)
NEXORA_ARCH=amd64
NR

# ---- theme ----
cp -a "$SRC/themes/nexora-theme/." "$INC/usr/share/themes/Nexora-Dark/"

# ---- wallpaper + logo ----
cp -a "$SRC/themes/nexora-wallpaper/nexora-wallpaper-2560x1440.png" "$INC/usr/share/backgrounds/nexora/nexora-wallpaper.png"
cp -a "$SRC/themes/nexora-logo/nexora-logo.svg" "$INC/usr/share/pixmaps/nexora/nexora-logo.svg"
if [ -f "$SRC/themes/nexora-logo/nexora-logo.png" ]; then
    cp -a "$SRC/themes/nexora-logo/nexora-logo.png" "$INC/usr/share/pixmaps/nexora/nexora-logo.png"
fi
cp -a "$SRC/themes/nexora-wallpaper/nexora-wallpaper-2560x1440.png" "$INC/usr/share/nexora/nexora-wallpaper.png"

# ---- plymouth boot splash ----
cp -a "$SRC/themes/nexora-plymouth/nexora.plymouth" "$INC/usr/share/plymouth/themes/nexora/nexora.plymouth"
cp -a "$SRC/themes/nexora-plymouth/nexora.script"   "$INC/usr/share/plymouth/themes/nexora/nexora.script"
if [ -f "$SRC/themes/nexora-logo/nexora-logo.png" ]; then
    cp -a "$SRC/themes/nexora-logo/nexora-logo.png" "$INC/usr/share/plymouth/themes/nexora/logo.png"
fi

# ---- applications ----
install -m 0755 "$SRC/system-manager/nexora-welcome/nexora-welcome.py" "$INC/usr/local/bin/nexora-welcome"
install -m 0644 "$SRC/system-manager/nexora-welcome/nexora-welcome.desktop" "$INC/usr/share/applications/nexora-welcome.desktop"
install -m 0755 "$SRC/cybersecurity/nexora-security-check/nexora-security-check" "$INC/usr/local/bin/nexora-security-check"
install -m 0644 "$SRC/cybersecurity/nexora-security-check/nexora-security-check.desktop" "$INC/usr/share/applications/nexora-security-check.desktop"

install -m 0755 "$SRC/ai/nexora-assistant/nexora-assistant.py" "$INC/usr/local/bin/nexora-assistant"
install -m 0644 "$SRC/ai/nexora-assistant/nexora-assistant.desktop" "$INC/usr/share/applications/nexora-assistant.desktop"

install -m 0755 "$SRC/system-manager/nexora-system/nexora-system.py" "$INC/usr/local/bin/nexora-system"
install -m 0644 "$SRC/system-manager/nexora-system/nexora-system.desktop" "$INC/usr/share/applications/nexora-system.desktop"
mkdir -p "$INC/usr/local/libexec"
install -m 0755 "$SRC/system-manager/nexora-system/nexora-system-helper" "$INC/usr/local/libexec/nexora-system-helper"
install -m 0755 "$SRC/cybersecurity/nexora-security/nexora-security.py" "$INC/usr/local/bin/nexora-security"
install -m 0644 "$SRC/cybersecurity/nexora-security/nexora-security.desktop" "$INC/usr/share/applications/nexora-security.desktop"
install -m 0755 "$SRC/cybersecurity/nexora-security/nexora-security-helper" "$INC/usr/local/libexec/nexora-security-helper"
# ---- data lab and store (0.6.0) ----
mkdir -p "$INC/usr/share/nexora/datalab/samples" "$INC/usr/share/nexora/store"
install -m 0755 "$SRC/data-lab/nexora-datalab.py" "$INC/usr/local/bin/nexora-datalab"
install -m 0644 "$SRC/data-lab/nexora-datalab.desktop" "$INC/usr/share/applications/nexora-datalab.desktop"
cp -a "$SRC/data-lab/samples/." "$INC/usr/share/nexora/datalab/samples/"
install -m 0755 "$SRC/app-store/nexora-store.py" "$INC/usr/local/bin/nexora-store"
install -m 0755 "$SRC/app-store/nexora-store-helper" "$INC/usr/local/libexec/nexora-store-helper"
install -m 0644 "$SRC/app-store/nexora-store.desktop" "$INC/usr/share/applications/nexora-store.desktop"
install -m 0644 "$SRC/app-store/catalog.json" "$INC/usr/share/nexora/store/catalog.json"

# ---- updates (0.7.0) ----
mkdir -p "$INC/usr/lib/systemd/system"
install -m 0755 "$SRC/updates/nexora-updates.py" "$INC/usr/local/bin/nexora-updates"
install -m 0755 "$SRC/updates/nexora-updates-helper" "$INC/usr/local/libexec/nexora-updates-helper"
install -m 0755 "$SRC/updates/nexora-updates-notify" "$INC/usr/local/bin/nexora-updates-notify"
install -m 0644 "$SRC/updates/nexora-updates.desktop" "$INC/usr/share/applications/nexora-updates.desktop"
install -m 0644 "$SRC/updates/nexora-apt-refresh.service" "$INC/usr/lib/systemd/system/nexora-apt-refresh.service"
install -m 0644 "$SRC/updates/nexora-apt-refresh.timer" "$INC/usr/lib/systemd/system/nexora-apt-refresh.timer"
cat > "$INC/etc/xdg/autostart/nexora-updates-notify.desktop" <<'NOTIFY'
[Desktop Entry]
Type=Application
Name=NEXORA update notice
Comment=Say once a day that updates are waiting
Exec=/usr/local/bin/nexora-updates-notify
Terminal=false
NoDisplay=true
OnlyShowIn=XFCE;
NOTIFY

install -m 0755 "$SRC/desktop/nexora-set-wallpaper" "$INC/usr/local/bin/nexora-set-wallpaper"
install -m 0644 "$SRC/desktop/nexora-set-wallpaper.desktop" "$INC/etc/xdg/autostart/nexora-set-wallpaper.desktop"
install -m 0644 "$SRC/cybersecurity/nexora-security-check/nexora-security-check.desktop" "$INC/usr/share/applications/nexora-security-check.desktop"

# ---- installer ----
# With NEXORA_INSTALLER=live, live-build adds the Debian installer to the ISO and
# an "Install NEXORA OS" entry to the boot menu. There is no desktop install icon
# in 0.1.0: Debian ships no in-session installer launcher package, and shipping a
# button that opens nothing would be a mockup. See installer/README.md.

echo "stage-branding: staged NEXORA ${VER} (${CODENAME}), installer=${INSTALLER}"
