#!/bin/bash
# Build the NEXORA OS ISO from core/live-build.
# Must run as root inside a Debian 13 (trixie) environment with live-build installed.
set -euo pipefail
cd "$(dirname "$0")/.."

export NEXORA_VERSION="${NEXORA_VERSION:-0.1.0}"
export NEXORA_CODENAME="${NEXORA_CODENAME:-nawah}"
export NEXORA_INSTALLER="${NEXORA_INSTALLER:-live}"

echo "== NEXORA build: version=$NEXORA_VERSION codename=$NEXORA_CODENAME installer=$NEXORA_INSTALLER"
echo "== host: $(. /etc/os-release && echo "$PRETTY_NAME")"
echo "== live-build: $(lb --version | head -n1)"
echo "== free disk: $(df -h . | awk 'NR==2 {print $4}')"

rm -rf build dist
mkdir -p build dist
cp -a core/live-build/auto core/live-build/config build/
bash scripts/stage-branding.sh build

(
    cd build
    lb config
    lb build
)

iso_src=$(find build -maxdepth 1 -name '*.iso' -type f | head -n1)
if [ -z "$iso_src" ]; then
    echo "BUILD FAILED: lb build finished without producing an ISO"
    exit 1
fi

iso_name="nexora-os-${NEXORA_VERSION}-amd64.iso"
mv "$iso_src" "dist/$iso_name"
( cd dist && sha256sum "$iso_name" > SHA256SUMS )

iso_size=$(stat -c%s "dist/$iso_name")
# GitHub rejects release assets of 2 GiB or more, and the public download link is
# the point of the nightly release. Fail here instead of after a 10 minute upload.
if [ "$iso_size" -ge 2147483648 ]; then
    echo "BUILD FAILED: $iso_name is $iso_size bytes, at or over the 2 GiB GitHub release"
    echo "asset limit. Trim core/live-build/config/package-lists/ and rebuild."
    exit 1
fi

if ! grep -q "NEXORA OS" build/binary/isolinux/live.cfg 2>/dev/null; then
    echo "BUILD FAILED: the boot menu is not branded (isolinux/live.cfg has no NEXORA label)."
    echo "Check core/live-build/config/hooks/binary/9000-nexora-boot-branding.hook.binary."
    exit 1
fi

if [ "$NEXORA_INSTALLER" = "live" ]; then
    if [ -d build/binary/install ]; then
        echo "installer: Debian installer present in the ISO (boot menu entry)"
    else
        echo "BUILD FAILED: installer mode is 'live' but build/binary/install is missing"
        exit 1
    fi
fi

bash scripts/verify-iso.sh "dist/$iso_name" build/binary/live/filesystem.squashfs
