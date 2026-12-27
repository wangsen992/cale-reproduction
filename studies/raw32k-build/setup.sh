#!/bin/bash
#SBATCH -C cpu
#SBATCH -q shared
#SBATCH -t 00:30:00
#SBATCH -n 1
#SBATCH -c 4
#SBATCH --mem=7G
#SBATCH --no-requeue
set -eo pipefail; umask 077; cd "$SLURM_SUBMIT_DIR"; source ./env.sh
mkdir setup-guard; python -m venv --system-site-packages venv; source venv/bin/activate
python -m pip install --require-hashes --no-deps --report install.json -r overlay.lock
python -c 'from importlib.metadata import version; assert version("torch")=="2.13.0+cu130" and version("mlx-cuda-13")=="0.32.5"'; python -m pip freeze > installed.txt; touch setup.ok
