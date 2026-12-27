#!/bin/bash
#SBATCH -C gpu&hbm80g
#SBATCH -q regular
#SBATCH -N 1
#SBATCH -n 1
#SBATCH --gpus-per-node=4
#SBATCH -t 08:00:00
#SBATCH --no-requeue
set -eo pipefail; umask 077; cd "$SLURM_SUBMIT_DIR"; source ./env.sh; source venv/bin/activate; test -f setup.ok; export OMP_NUM_THREADS=4
P=$(realpath "${PARENT:?set PARENT to the verified parent snapshot directory}"); test -r "$P/model.safetensors.index.json"; mkdir build-run; cd build-run
(cd "$P"; sha256sum -c "$ROOT/inputs/shards.sha256"; sha256sum -c "$ROOT/inputs/metadata.sha256") >parent-verification.log
srun -n1 --gpus-per-task=1 python "$ROOT/code/operator_gate.py"
srun -n1 --gpus-per-task=1 python "$ROOT/code/diag.py"; grep -q 'SUBPROCESS_OK diff=0.0 params=100849' nested.stdout; srun -n1 --gpus-per-task=1 python child.py >serial.stdout; grep -q 'SUBPROCESS_OK diff=0.0 params=100849' serial.stdout
mkdir out; srun -n1 --gpus-per-task=1 python -u "$ROOT/code/adapted_build.py" "$L/unified_smooth_lab/u17d_raw32k.py" --cache_dir "$P" --out_dir "$PWD/out"; sha256sum out/*.safetensors out/*.manifest.json > export.sha256; sha256sum out/*.pt > calibration-inputs.sha256; touch complete
