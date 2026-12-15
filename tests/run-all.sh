#!/bin/bash
# Run every test that does not need a full ISO build.
# The ISO itself is checked by scripts/verify-iso.sh right after the build.
set -uo pipefail
cd "$(dirname "$0")/.."
rc=0
for t in tests/check-repo.sh tests/test-config.sh tests/test-apps.sh tests/test-boot-branding.sh; do
    echo "== $t"
    if ! bash "$t"; then
        rc=1
    fi
done
echo "== python3 tests/test-assistant-client.py"
python3 tests/test-assistant-client.py || rc=1
echo "== python3 tests/test-system-manager.py"
python3 tests/test-system-manager.py || rc=1
echo "== python3 tests/test-installer-branding.py"
python3 tests/test-installer-branding.py || rc=1
echo "== python3 tests/test-security-centre.py"
python3 tests/test-security-centre.py || rc=1
echo "== python3 tests/test-datalab.py"
python3 tests/test-datalab.py || rc=1
echo "== python3 tests/test-store.py"
python3 tests/test-store.py || rc=1
echo "== python3 tests/test-updates.py"
python3 tests/test-updates.py || rc=1

if [ "$rc" -eq 0 ]; then
    echo "== all local tests passed"
else
    echo "== FAILURES ABOVE"
fi
exit "$rc"
