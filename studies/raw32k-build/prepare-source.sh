#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"; test ! -e source
rev=9cbb4d55336d643b2e4296bfda7d57e421fe6206
git init -q source; git -C source remote add origin "${CALE_SOURCE_REMOTE:-https://github.com/ParkingSoman/Cale_Experimentation.git}"; git -C source sparse-checkout init --no-cone; git -C source sparse-checkout set --no-cone '/labs/**/*.py' '/archive/qwen4_early/**/*.py' '/labs/**/*.sh' '/archive/qwen4_early/**/*.sh'; git -C source fetch --depth=1 --filter=blob:none origin "$rev"; git -C source checkout --detach FETCH_HEAD; test "$(git -C source rev-parse HEAD)" = "$rev"; cp code/u17d_raw32k.py source/labs/unified_smooth_lab/u17d_raw32k.py
