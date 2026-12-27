# Reproduce the standalone Raw32K test (release 1)

Question: can the adapted public U17D_1 export match 36 layers, 2,961,235,520 floating elements, run without its parent and achieve ≥3/6 plus a bicycle pass? This is NOT a bit-identical claim about the author's original build. `reference/contract.json` freezes scope. Attempt 018: standalone **1/6, bicycle fail**, only OpenBook passed; hooked build **3/6, bicycle fail**. See reference/RESULT.md for limitations. Do not count build successes as standalone results. Mac is a different backend, not the reference replay platform.

**Start from this folder in a fresh clone.** It contains the source, tokenizer, manifests, protocols and archived evidence; no tarball is needed. Verify `sha256sum -c CONTENTS.sha256` (`shasum -a 256 -c CONTENTS.sha256` on macOS). `python3 compare.py reference` is an **audit-only** zero-GPU check; it is not inference.

**To replay the frozen checkpoint (A),** download only `model/*` from [the public reconstruction repository at the verified revision](https://huggingface.co/wangsen992/cale-raw32k-3b-reconstruction/tree/003625b0b95e7330faecb9055d67da9501751529) into this folder. Verify the exact bytes against this repository's reference. No Hugging Face account is needed for the public download. On Perlmutter, data staging and inference must follow local policy.

```sh
hf download wangsen992/cale-raw32k-3b-reconstruction \
  --revision 003625b0b95e7330faecb9055d67da9501751529 --include 'model/*' --local-dir .
sha256sum -c reference/checkpoint.sha256
```

The revision and all file checksums should be recorded with any new results. Rebuilding (B) does not use or require this export; it uses the pinned public parent. Neither path requires any private credentials, environment, scratch data, or precomputed calibration from the original researcher.

**Reference environment:** NERSC Perlmutter Linux x86_64, Python 3.12 in `pytorch/2.13.0`, CUDA 13.0, A100, TF32 off. A compatible non-NERSC host needs an equivalent base module/container, NVIDIA libs and scheduler adaptation; that route is not validated. PyPI overlay lock pins exact wheel URLs + SHA-256 on top of the module; `reference/module-freeze.txt` is descriptive, not a pip install file. Use an empty project scratch workspace with ~200 GiB free for the full rebuild, one 80 GiB A100 for the parent (full node reserved for RAM), then exactly one shared A100 for cold inference. Jobs are never requeued. Use your allocation and permitted network/compute nodes, check quota, and keep job IDs and logs. GPU-node budget for original study was 49h cumulative, not authorization to spend on another person's account.

**Common setup** (bash, from extracted raw32k-v1, on Perlmutter):
```
export ACCOUNT=YOUR_GPU_ACCOUNT
E=$(sbatch --parsable -A "$ACCOUNT" -C gpu -q shared --gpus=1 -c32 -t 00:15:00 setup.sh)
```
Setup needs network access to the pinned package host (or pre-staged wheels installed by their exact hashes). Source is already included, MIT license attached: public ParkingSoman/Cale_Experimentation at `9cbb4d55336d643b2e4296bfda7d57e421fe6206` with the separate reconstruction driver added. `prepare-source.sh` reconstructs this checkout if `source/` is absent. No parent or task outputs are loaded from `reference/` during build: it contains expected answers for comparison, not training data. The cold verifier uses only the expected architecture manifest.

**A. Evaluate the supplied checkpoint** without rebuilding or downloading a parent. Set NO_PARENT_ON_HOST only in a genuinely teacher-free environment. If a parent snapshot is present, instead export PARENT to its absolute directory, remove other accessible copies, and leave NO_PARENT_ON_HOST unset. The cold process masks PARENT with a temporary filesystem; data resolution is offline.
```
export MODEL_DIR="$PWD/model" COLD_RUN=cold-replay NO_PARENT_ON_HOST=1
sbatch -A "$ACCOUNT" --dependency=afterok:$E --kill-on-invalid-dep=yes cold.sh
```

**B. Rebuild from public weights**, then independently evaluate the NEW artifact. The original checkpoint archive is not needed. On a permitted Linux transfer host, from `inputs/`, run `bash stage-parent.sh`; this fetches the exact files from `Qwen/Qwen4-35B-A3B@c93e56b88723044caa5fb44d752795e41f7a0cc8`. You can instead use an existing unmodified snapshot; the build checks all 33 shard hashes and metadata. From the release root:
```
unset MODEL_DIR NO_PARENT_ON_HOST
export PARENT="$PWD/inputs/Qwen4-35B-A3B/c93e56b88723044caa5fb44d752795e41f7a0cc8"
export COLD_RUN=cold-rebuilt
B=$(sbatch --parsable -A "$ACCOUNT" --dependency=afterok:$E --kill-on-invalid-dep=yes build.sh)
sbatch -A "$ACCOUNT" --dependency=afterok:$B --kill-on-invalid-dep=yes cold.sh
```
No new extraction is performed unless B is submitted. Use a fresh root to repeat B. The setup, build, and each named cold run refuse to reuse existing result directories. Never submit retries to get a better score. A failed numerical or integrity gate is inconclusive, not a failed reasoning answer.

**Compare:** `python3 compare.py cold-replay` or `python3 compare.py cold-rebuilt`. Look separately at architecture/size, exact safetensors SHA, six individual labels, bicycle, token IDs and stop reasons. Do not use Slurm exit status as a scientific verdict. `build-run/export.sha256`, `build-run/calibration-inputs.sha256`, build JSON, cold JSON and JSONL remain available. The second seating prompt incorporates the model's first reply, so if initial generations differ its prompt IDs can legitimately differ too; investigate rather than declaring bitwise parity. For the rebuild, inspect the build JSON's live_audits and ood_audits separately. This kit freezes the existing primary graders and does not retrospectively add a manual ground-truth rubric. A clean run by the original team is a rehearsal, not independent human replication. The original weights remain subject to the supplied parent license; the reconstructed export is not an official Qwen or Cale release.
