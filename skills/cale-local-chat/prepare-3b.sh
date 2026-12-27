#!/bin/bash
# Minimal chat preparation; no CUDA, parent weights, grader or benchmark run.
set -euo pipefail
umask 077
[[ $(uname -sm) == 'Darwin arm64' && $# == 1 ]] || { echo 'Usage: bash prepare-3b.sh NEW_WORKSPACE (Apple Silicon)' >&2; exit 2; }
kit=$(cd "$(dirname "$0")/../../studies/published-3b-mac" && pwd); mkdir "$1"; cd "$1"; root=$PWD
[[ $(df -Pk . | awk 'END{print $4}') -ge 12582912 ]] || { echo 'Allow 12 GiB free for 3B setup' >&2; exit 1; }
git init -q upstream; git -C upstream remote add origin https://github.com/ParkingSoman/Cale_Experimentation.git
git -C upstream sparse-checkout init --no-cone; git -C upstream sparse-checkout set --no-cone '/labs/**/*.py' '/archive/**/*.py'; git -C upstream fetch --depth=1 --filter=blob:none origin a2c0a5f1e4fbc1ad5eaf836d8ae57fe6aa14ee4d; git -C upstream checkout --detach FETCH_HEAD
uv venv --python 3.12.13 --no-python-downloads mlx-env; uv pip sync --python mlx-env/bin/python "$kit/mlx.lock"
mkdir model tokenizer-compat
while read -r hash name; do
 case "$name" in tokenizer-compat/*) dest=$name; url="https://huggingface.co/Qwen/Qwen4-35B-A3B/resolve/c93e56b88723044caa5fb44d752795e41f7a0cc8/$name";; *) dest=model/$name; url="https://huggingface.co/parkingsoman/Qwen4-35B-A3B-3B-Reasoning-Core-BF16/resolve/3a3acaf3dd60e557e9f19d7326421622e7117e54/$name";; esac
 curl --proto '=https' --proto-redir '=https' -fLsS --retry 2 "$url" -o "$dest.partial"; printf '%s  %s\n' "$hash" "$dest.partial" | shasum -a 256 -c -; mv "$dest.partial" "$dest"
done < "$kit/input-sha256.txt"
printf 'Prepared: %s\n' "$root"
