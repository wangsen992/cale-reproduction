#!/usr/bin/env bash
# File transfer only; run from the dedicated scratch project directory.
set -eu
umask 077
rev=c93e56b88723044caa5fb44d752795e41f7a0cc8
root="Qwen4-35B-A3B/$rev"
mkdir -p "$root"
trap 'rc=$?; printf "exit=%d time=%s\n" "$rc" "$(date -u)" > transfer.exit' EXIT
while IFS=$'\t' read -r name size; do
  dest="$root/$name"
  mkdir -p "$(dirname "$dest")"
  if [[ -f "$dest" && $(stat -c %s "$dest") == "$size" ]]; then continue; fi
  printf '%s downloading %s\n' "$(date -u)" "$name"
  curl -fLsS --connect-timeout 20 --speed-time 120 --speed-limit 1024 --max-time 5400 -C - -o "$dest.part" "https://huggingface.co/Qwen/Qwen4-35B-A3B/resolve/$rev/$name"
  [[ $(stat -c %s "$dest.part") == "$size" ]] || exit 2
  mv "$dest.part" "$dest"
done < files.tsv
printf 'Transfer complete; byte counts checked (not content hashes).\n'
