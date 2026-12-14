#!/bin/bash
# Entry point used by .github/workflows/build-iso.yml inside the Debian trixie container.
set -euo pipefail
cd "$(dirname "$0")/.."
export NEXORA_VERSION="${NEXORA_VERSION:-0.1.0}"
export NEXORA_CODENAME="${NEXORA_CODENAME:-nawah}"
export NEXORA_INSTALLER="${NEXORA_INSTALLER:-live}"

bash tests/check-repo.sh
bash scripts/build-iso.sh
