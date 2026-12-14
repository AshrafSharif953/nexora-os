#!/bin/bash
# Static checks that need no Debian toolchain: repo shape, script syntax,
# hook permissions, package-list naming. Runs in CI before the ISO build.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0

required="core desktop ai cybersecurity developer-studio data-lab system-manager app-store installer packages themes localization security tests scripts docs README.md LICENSE"
for item in $required; do
    if [ ! -e "$item" ]; then
        echo "MISSING: $item"
        fail=1
    fi
done

for f in scripts/*.sh tests/*.sh core/live-build/auto/config; do
    [ -f "$f" ] || continue
    if ! bash -n "$f"; then
        echo "SYNTAX ERROR: $f"
        fail=1
    fi
done

for f in core/live-build/auto/config core/live-build/config/hooks/live/*.hook.chroot core/live-build/config/binary_local-hooks/*.binary; do
    [ -f "$f" ] || continue
    if [ ! -x "$f" ]; then
        echo "NOT EXECUTABLE: $f"
        fail=1
    fi
    if ! bash -n "$f"; then
        echo "SYNTAX ERROR: $f"
        fail=1
    fi
done

for f in core/live-build/config/package-lists/*; do
    [ -f "$f" ] || continue
    case "$f" in
        *.list.chroot) ;;
        *) echo "BAD PACKAGE LIST NAME: $f (must end in .list.chroot)"; fail=1 ;;
    esac
done

if [ ! -s core/live-build/config/package-lists/nexora-desktop.list.chroot ]; then
    echo "MISSING DESKTOP PACKAGE LIST"
    fail=1
fi

if [ "$fail" -ne 0 ]; then
    echo "check-repo: FAILED"
    exit 1
fi
echo "check-repo: OK"
