#!/bin/bash
# Remove all build output. Safe to run at any time.
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf build dist
echo "cleaned build/ and dist/"
