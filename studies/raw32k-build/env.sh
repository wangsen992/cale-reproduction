# Source in a dedicated clean workspace on Perlmutter. Do not inherit unrelated Python modules.
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
module load pytorch/2.13.0
export PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HOME="$ROOT/empty-cache" NVIDIA_TF32_OVERRIDE=0
NVIDIA=/global/common/software/nersc9/pytorch/2.13.0/lib/python3.12/site-packages/nvidia
test -r "$NVIDIA/cudnn/lib/libcudnn.so.9"; for d in "$NVIDIA"/*/lib; do export LD_LIBRARY_PATH="$d:${LD_LIBRARY_PATH:-}"; done
L="$ROOT/source/labs"; A="$ROOT/source/archive/qwen4_early"; export PYTHONPATH="$L/unified_smooth_lab:$L/local_mac_lab/pillar2_lab:$L/local_mac_lab:$A/geometry_canvas/boundary:$A/vector_purify_lab:$A/zero_text_stream:$A/geometry_canvas"
