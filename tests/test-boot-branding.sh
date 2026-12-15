#!/bin/bash
# Test the binary-stage boot branding hook the way live-build runs it:
# from inside the binary/ tree, on live-build's own generated menu files.
#
# This is the hook that silently did nothing in 0.1.0 and left the ISO saying
# "Live system (amd64)". The test proves three things:
#   1. it rewrites the real file shapes live-build produces,
#   2. it refuses to pass when it changed nothing (exit 1),
#   3. it works from the build root too, not only from inside binary/.
set -uo pipefail
cd "$(dirname "$0")/.."

HOOK="$PWD/core/live-build/config/hooks/live/9000-nexora-boot-branding.binary"
WORK=$(mktemp -d)
fail=0

check() {
    if [ "$2" = "1" ]; then
        echo "ok:   $1"
    else
        echo "FAIL: $1"
        fail=1
    fi
}

make_tree() {
    local root="$1"
    mkdir -p "$root/isolinux" "$root/boot/grub"
    cat > "$root/isolinux/live.cfg" <<'EOF'
label live-amd64
	menu label ^Live system (amd64)
	menu default
	linux /live/vmlinuz
	append boot=live components splash

label live-amd64-failsafe
	menu label Live system (amd64 fail-safe mode)
EOF
    cat > "$root/isolinux/menu.cfg" <<'EOF'
menu title Boot menu
include stdmenu.cfg
EOF
    cat > "$root/boot/grub/grub.cfg" <<'EOF'
menuentry "Live system (amd64)" --hotkey=l {
	linux /live/vmlinuz
}
EOF
    cat > "$root/boot/grub/install_start.cfg" <<'EOF'
menuentry 'Start installer' --hotkey=i {
	linux	/install/gtk/vmlinuz vga=788  --- quiet
}

menuentry 'Start installer with speech synthesis' --hotkey=s {
	linux	/install/gtk/vmlinuz speakup.synth=soft vga=788  --- quiet
}
EOF
    cat > "$root/isolinux/install.cfg" <<'EOF'
label install
	menu label Start ^installer
	menu label Start installer with ^speech synthesis
EOF
}

# 1. run the way live-build does: cwd is binary/, hook called from the parent
make_tree "$WORK/one/binary"
( cd "$WORK/one/binary" && "$HOOK" ) > "$WORK/one.log" 2>&1
rc=$?
check "hook exits 0 inside a real binary tree" "$([ "$rc" -eq 0 ] && echo 1 || echo 0)"
grep -q 'NEXORA OS (live)' "$WORK/one/binary/isolinux/live.cfg" && ok=1 || ok=0
check "isolinux/live.cfg now says NEXORA OS" "$ok"
grep -q 'NEXORA OS live' "$WORK/one/binary/boot/grub/grub.cfg" && ok=1 || ok=0
check "grub.cfg now says NEXORA OS" "$ok"
grep -q 'menu title NEXORA OS' "$WORK/one/binary/isolinux/menu.cfg" && ok=1 || ok=0
check "isolinux/menu.cfg title renamed" "$ok"
grep -q "menuentry 'Install NEXORA OS'" "$WORK/one/binary/boot/grub/install_start.cfg" && ok=1 || ok=0
check "grub installer entry renamed" "$ok"
grep -q 'menu label Install NEXORA OS$' "$WORK/one/binary/isolinux/install.cfg" && ok=1 || ok=0
check "isolinux installer label renamed" "$ok"
grep -q 'menu label Install NEXORA OS (speech synthesis)' "$WORK/one/binary/isolinux/install.cfg" && ok=1 || ok=0
check "isolinux speech-synthesis installer label renamed" "$ok"
grep -q 'branded' "$WORK/one.log" && ok=1 || ok=0
check "hook reports what it branded" "$ok"

# 2. idempotent: a second run has nothing to change and must fail loudly
( cd "$WORK/one/binary" && "$HOOK" ) > "$WORK/two.log" 2>&1
rc=$?
check "second run fails instead of passing silently" "$([ "$rc" -ne 0 ] && echo 1 || echo 0)"

# 3. works from the build root as well
make_tree "$WORK/three/binary"
( cd "$WORK/three" && "$HOOK" ) > "$WORK/three.log" 2>&1
rc=$?
check "hook works from the build root" "$([ "$rc" -eq 0 ] && echo 1 || echo 0)"
grep -q 'NEXORA OS (live)' "$WORK/three/binary/isolinux/live.cfg" && ok=1 || ok=0
check "build-root run branded live.cfg" "$ok"

# 4. no binary tree at all is an error, not a no-op
mkdir -p "$WORK/four"
( cd "$WORK/four" && "$HOOK" ) > "$WORK/four.log" 2>&1
rc=$?
check "missing tree is an error" "$([ "$rc" -ne 0 ] && echo 1 || echo 0)"

# 5. the medium names NEXORA OS, not Debian, in .disk/info
mkdir -p "$WORK/disk/binary/.disk"
echo 'Debian GNU/Linux 13.0 "trixie" - Official amd64 LIVE/INSTALL Binary' > "$WORK/disk/binary/.disk/info"
mkdir -p "$WORK/disk/binary/isolinux"
echo 'menu title Boot menu' > "$WORK/disk/binary/isolinux/menu.cfg"
( cd "$WORK/disk/binary" && NEXORA_VERSION=9.9.9 NEXORA_CODENAME=test "$HOOK" ) > "$WORK/disk.log" 2>&1
rc=$?
check ".disk/info run exits 0" "$([ "$rc" -eq 0 ] && echo 1 || echo 0)"
grep -q '^NEXORA OS 9.9.9 "test"' "$WORK/disk/binary/.disk/info" && ok=1 || ok=0
check ".disk/info names NEXORA OS with the build version" "$ok"

# 5. the menu title carries the version the image was built as, not a hard-coded one
#    (it said "NEXORA OS 0.2" on a 0.3.0 ISO until this was fixed)
make_tree "$WORK/five/binary"
( cd "$WORK/five/binary" && NEXORA_VERSION=9.9.9 "$HOOK" ) > "$WORK/five.log" 2>&1
rc=$?
check "hook takes the version from the environment" "$([ "$rc" -eq 0 ] && echo 1 || echo 0)"
grep -q 'menu title NEXORA OS 9.9.9' "$WORK/five/binary/isolinux/menu.cfg" && ok=1 || ok=0
check "menu title carries the build version" "$ok"

rm -rf "$WORK"
if [ "$fail" -ne 0 ]; then
    echo "test-boot-branding: FAILED"
    exit 1
fi
echo "test-boot-branding: OK"
