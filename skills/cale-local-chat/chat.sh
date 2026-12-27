#!/bin/bash
set -euo pipefail
umask 077
[[ $# -ge 2 && $# -le 3 && ( $1 == 3b || $1 == 5.9b ) ]] || { echo 'Usage: bash chat.sh 3b|5.9b PREPARED_WORKSPACE [plain-text prompt]' >&2; exit 2; }
arm=$1; work=$(cd "$2" && pwd -P); here=$(cd "$(dirname "$0")" && pwd -P); repo=$(cd "$here/../.." && pwd -P); pi_bin=$(command -v pi); [[ $(pi --version) == 1.6.0 ]] || { echo 'Expected Pi 1.6.0' >&2; exit 2; }
[[ $(uname -sm) == 'Darwin arm64' ]] || exit 2
if [[ $arm == 5.9b ]]; then
  py=$work/.venv/bin/python
  (cd "$work/model" && shasum -a 256 -c "$repo/studies/published-5.9b-mac/published-release.SHA256SUMS") >/dev/null
else
  py=$work/mlx-env/bin/python
  rev=a2c0a5f1e4fbc1ad5eaf836d8ae57fe6aa14ee4d
  [[ $(git -C "$work/upstream" rev-parse HEAD) == "$rev" && -z $(git -C "$work/upstream" status --porcelain --untracked-files=all) ]] || { echo 'Expected clean pinned upstream checkout' >&2; exit 2; }
  (cd "$work" && awk '{if ($2 !~ /^tokenizer-compat\//) $2="model/" $2; print $1 "  " $2}' "$repo/studies/published-3b-mac/input-sha256.txt" | shasum -a 256 -c -) >/dev/null
fi
[[ -x $py ]]; state=$(mktemp -d "${TMPDIR:-/tmp}/cale-chat.XXXXXXXX"); pid=''
cleanup(){ if [[ -n $pid ]]; then kill "$pid" 2>/dev/null || :; wait "$pid" 2>/dev/null || :; fi; rm -rf -- "$state"; }; trap cleanup EXIT; trap 'exit 130' INT TERM HUP
mkdir "$state/chat" "$state/home" "$state/agent"; cd "$state/chat"; printf '%s\n' '{"compaction":{"enabled":false,"reserveTokens":64},"retry":{"enabled":false}}' >"$state/agent/settings.json"
# Inherit no cloud keys, API base URLs, proxy, NODE_OPTIONS, or user Python config.
export CALE_CHAT_KEY=$(openssl rand -hex 32)
clean(){ /usr/bin/env -i HOME="$state/home" PATH="$PATH" TERM="${TERM:-dumb}" TMPDIR="$state" NO_PROXY=127.0.0.1,localhost HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 PI_CODING_AGENT_DIR="$state/agent" CALE_CHAT_KEY="$CALE_CHAT_KEY" "$@"; }
# exec inside background subshell so pid belongs to the server (not a shell wrapper).
(exec /usr/bin/env -i HOME="$state/home" TMPDIR="$state" PATH="$PATH" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 CALE_CHAT_KEY="$CALE_CHAT_KEY" "$py" -IB "$here/server.py" "$arm" "$work" "$state/agent") >"$state/server.log" 2>&1 & pid=$!
for i in {1..180}; do [[ -f "$state/agent/models.json" ]] && break; kill -0 "$pid" 2>/dev/null || { tail -15 "$state/server.log" >&2; exit 1; }; sleep 1; done
[[ -f "$state/agent/models.json" ]] || { echo 'Local server startup timed out' >&2; exit 1; }
args=(--offline --no-session --no-tools --no-extensions --no-mcp --no-context-files --no-skills --no-prompt-templates --no-approve --provider cale-local --model "cale-$arm" --system-prompt 'Local text chat.')
if [[ $# == 3 ]]; then [[ -n $3 && $3 != [-@!]* ]] || { echo 'Pass plain text only' >&2; exit 2; }; args+=(-p "$3"); fi
clean "$pi_bin" "${args[@]}"
