# Repeat the 3B README audit on Apple Silicon

For this study the pinned repository `ParkingSoman/Cale_Experimentation` is at `a2c0a5f1e4fbc1ad5eaf836d8ae57fe6aa14ee4d`, published model `parkingsoman/Qwen4-35B-A3B-3B-Reasoning-Core-BF16` at `3a3acaf3dd60e557e9f19d7326421622e7117e54`, and tokenizer `Qwen/Qwen4-35B-A3B` at `c93e56b88723044caa5fb44d752795e41f7a0cc8`. Source is read from the **GitHub**, not HF, revision. The output directory must not exist. No cloud endpoint, parent model, account, Apple M5 or Slurm allocation is required for this M3-comparable audit. Do not call timing an M5 replication.

From a clean copy of this directory, with git, curl, uv and Python 3.12 on macOS, or reusing existing checked inputs:

```bash
# If upstream/ is not present:
git init upstream && git -C upstream remote add origin https://github.com/ParkingSoman/Cale_Experimentation.git
git -C upstream sparse-checkout init --no-cone
git -C upstream sparse-checkout set --no-cone '/labs/**/*.py' '/archive/**/*.py' '/prototypes/qwen4-3b-reasoning-core/*' '/labs/**/*.md' '/labs/**/*.sh'
git -C upstream fetch --depth=1 --filter=blob:none origin a2c0a5f1e4fbc1ad5eaf836d8ae57fe6aa14ee4d
git -C upstream checkout --detach FETCH_HEAD
uv venv --python 3.12 mlx-env && uv pip sync --python mlx-env/bin/python mlx.lock
uv venv --python 3.12 official-env && uv pip sync --python official-env/bin/python official.lock
uv venv --python 3.12 validation-env && uv pip install --python validation-env/bin/python jsonschema==4.26.0
mkdir -p model tokenizer-compat
for ext in manifest.json safetensors; do f=u17d_1_36l_raw32k_milestone1_sub3b_bf16.$ext; curl -fLsS --retry 2 https://huggingface.co/parkingsoman/Qwen4-35B-A3B-3B-Reasoning-Core-BF16/resolve/3a3acaf3dd60e557e9f19d7326421622e7117e54/$f -o model/$f; done
for f in chat_template.jinja merges.txt vocab.json tokenizer_config.json tokenizer.json; do curl -fLsS --retry 2 https://huggingface.co/Qwen/Qwen4-35B-A3B/resolve/c93e56b88723044caa5fb44d752795e41f7a0cc8/tokenizer-compat/$f -o tokenizer-compat/$f; done
export MODEL_DIR="$PWD/model" TOKENIZER_DIR="$PWD/tokenizer-compat" MLX_PYTHON="$PWD/mlx-env/bin/python" VALIDATION_PYTHON="$PWD/validation-env/bin/python"
bash run.sh replay
bash trace/run.sh replay
```

`run.sh` checks frozen protocol hashes and the contract schema. It captures the unmodified prototype launcher exit/log, then makes two fresh offline MLX processes; actual checkpoint and tokenizer paths, hashes, device and installed runtime versions are recorded inside both processes. The 54 calls per process include 13 GLk items, tool-format tests (no tool execution), Socratic, arithmetic, entity copy and OOD. See `comparison.json` for independent-run equality, `cold-transcripts.jsonl` for input/output IDs, stop reasons and text. Timing is not expected to repeat exactly. A new output directory permits another pair without overwriting evidence.

`trace/run.sh` separately exercises the native-reasoning-off trace adapter against all 72 published frozen prompts, using the pinned upstream batch and exact loop-stop function. It only uses the declarative inputs, never executes generated code. It preserves every ID and marks any Python candidate needing execution as ungraded. The published 69-case screen and its teacher-format prompt-ID JSONs are not bundled by the upstream commit. Any all-72 result must be distinguished from its screened subset. The supplemental B3 throughput uses upstream trace batch decoding on the first three trivia prompts; it is NOT the undocumented workload behind 59 tok/s. Neither that run nor the MLX cold harness measures the parent/hooked TRAIN-36 probability metrics. Do not substitute archived values for new measurements.

Post-run checks (from release root, same environment variables):
```bash
for n in 1 2; do "$MLX_PYTHON" code/regrade.py replay/run$n; done
python3 trace/score_native.py replay/trace-native/trace.jsonl > replay/trace-native/strict.json
python3 trace/final_grade.py replay/trace-native > replay/trace-native/graded.json
# To repeat the trace, use another completed output directory (or copy startup.json to new/run1 and the successful exit marker to new/exit).
# Optional flag-only diagnostic, expected nonzero in this revision:
bash diagnose-cli.sh replay
```
The evidence archive omits local absolute-path symlinks to inputs and does not contain the 5.5 GiB checkpoint. Do not reuse the historical output directory for reruns. The setup above reconstructs the input paths for new outputs. Verify SHA256SUMS inside the extracted archive before running; exact generated tokens are a stronger test than matching scores.
