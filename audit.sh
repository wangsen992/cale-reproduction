#!/usr/bin/env bash
# Verify and summarize recorded results without downloading or running any model.
set -euo pipefail
cd -- "$(dirname -- "$0")"
python=${PYTHON:-python3}
command -v "$python" >/dev/null
function check() {
  if command -v sha256sum >/dev/null; then sha256sum --quiet -c "$1"; else shasum -a 256 --quiet -c "$1"; fi
}
(
  cd studies/raw32k-build
  check CONTENTS.sha256
  "$python" compare.py reference
)
(
  cd studies/published-3b-mac
  check SHA256SUMS
  check freeze.sha256
  check trace/freeze.sha256
  cd evidence
  "$python" ../code/compare.py
)
(
  cd studies/published-5.9b-mac
  check frozen.sha256
  check suite-sources.sha256
  "$python" audit.py
)
