#!/bin/bash
#SBATCH -C gpu
#SBATCH -q shared
#SBATCH -N 1
#SBATCH -n 1
#SBATCH --gpus=1
#SBATCH --cpus-per-task=32
#SBATCH -t 01:00:00
#SBATCH --no-requeue
set -eo pipefail; umask 077; cd "$SLURM_SUBMIT_DIR"; source ./env.sh; source venv/bin/activate; export OMP_NUM_THREADS=2; test -f setup.ok
run=${COLD_RUN:-cold-run}; [[ $run =~ ^cold-[a-zA-Z0-9_-]+$ ]]; mkdir "$run"; cd "$run"; cp "$ROOT/reference/upstream-manifest.json" .; mkdir cold-inputs; cp -R "$ROOT/tokenizer-compat" cold-inputs/; ln -s "${MODEL_DIR:-$ROOT/build-run/out}" out
if [[ -n "${MODEL_DIR:-}" ]]; then (cd "$ROOT"; awk '/  model\// {sub(/  model\//,"  "); print}' reference/checkpoint.sha256) > model.sha256; (cd out; sha256sum -c "$ROOT/$run/model.sha256"); else test -f "$ROOT/build-run/complete"; sha256sum -c "$ROOT/build-run/export.sha256"; fi
(cd cold-inputs; grep '  tokenizer-compat/' "$ROOT/reference/checkpoint.sha256" | sha256sum -c -)
# If a parent exists, require its real path so it can be hidden before inference.
mounts=(); if [[ -n "${PARENT:-}" ]]; then mounts+=(--tmpfs "$(realpath "$PARENT")"); else test "${NO_PARENT_ON_HOST:-}" = 1; fi
srun -n1 --gpus-per-task=1 bwrap --dev-bind / / "${mounts[@]}" -- python -u "$ROOT/code/cold.py"; python "$ROOT/compare.py" .; touch complete
