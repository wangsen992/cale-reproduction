#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
[ "$(/usr/bin/uname -m)" = arm64 ] && [ "$(/usr/bin/uname -s)" = Darwin ] || { echo 'Requires Apple Silicon macOS' >&2; exit 1; }
if [ "$#" -gt 0 ] && { [ "$#" -ne 2 ] || [ "$1" != --model-dir ]; }; then
    echo 'Usage: bash prepare.sh [--model-dir EXISTING_RELEASE_DIR]' >&2; exit 2
fi
[ ! -e .venv ] && [ ! -e runtime-state.json ] || { echo 'Use a freshly extracted kit for setup; no existing environment overwritten.' >&2; exit 1; }
/usr/bin/shasum -a 256 -c CONTENTS.sha256 > kit-integrity.log
uv --version > setup.log
uv venv --python 3.12.13 --no-python-downloads .venv >> setup.log 2>&1
uv pip sync --python .venv/bin/python --require-hashes --link-mode copy runtime.lock >> setup.log 2>&1
.venv/bin/python runtime_stamp.py record >> setup.log
.venv/bin/python verify_boundary.py >> setup.log
if [ "$#" -eq 2 ]; then
    target="$(cd -- "$2" && pwd -P)"
    [ ! -e model ] && [ ! -L model ] || { echo 'Model path already exists; no path overwritten.' >&2; exit 1; }
    ln -s "$target" model
    manifest="$PWD/published-release.SHA256SUMS"
    (cd model && /usr/bin/shasum -a 256 -c "$manifest") > download.log
    printf '%s\n' 'Existing public release verified without copying or editing' > download.verified
else
    [ ! -L model ] || { echo 'Refusing downloads through a model symlink.' >&2; exit 1; }
    .venv/bin/python -u fetch_release.py > download.log
fi
printf '%s\n' 'Runtime, checkpoint and exact X2 containment entrypoint verified' > prepared.ok
printf '%s\n' 'Ready. Run: .venv/bin/python run_replay.py'
