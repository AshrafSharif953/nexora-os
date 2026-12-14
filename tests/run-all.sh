#!/bin/bash
# Run every test that does not need a full ISO build.
# The ISO itself is checked by scripts/verify-iso.sh right after the build.
set -uo pipefail
cd "$(dirname "$0")/.."
rc=0
for t in tests/check-repo.sh tests/test-config.sh tests/test-apps.sh; do
    echo "== $t"
    if ! bash "$t"; then
        rc=1
    fi
done
if [ "$rc" -eq 0 ]; then
    echo "== all local tests passed"
else
    echo "== FAILURES ABOVE"
fi
exit "$rc"
