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

if [ "$NEXORA_INSTALLER" = "live" ]; then
    if [ -d build/binary/install ]; then
        echo "installer: Debian installer present in the ISO (boot menu entry)"
    else
        echo "BUILD FAILED: installer mode is 'live' but build/binary/install is missing"
        exit 1
    fi
fi

bash scripts/verify-iso.sh "dist/$iso_name" build/binary/live/filesystem.squashfs
