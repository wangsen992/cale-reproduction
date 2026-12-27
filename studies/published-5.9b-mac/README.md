# Cale 5.90B: published-checkpoint study replay, v3

This kit has two entry points. Neither rebuilds the model, reads the parent model, or uses cloud compute. The reference is the verified public 4-bit release on an 18 GiB Apple M3 Pro, not the author's original build-stage or M5 Max run. See the [completed v3 rehearsal](REHEARSAL.md) for what repeated and what differed.

## A. Audit the archived study without a GPU, model, or network

From this study directory in a fresh clone, with Python **3.11+**:

```sh
shasum -a 256 -c CONTENTS.sha256
python3 audit.py > reference-audit.json
```

This checks the packaged files, reconstructs auto-score totals and pass sets from archived per-case grades, and compares raw prompt/output IDs, stops and transcripts. It **does not execute the model's code or re-run the old grader**. `reference/RESULT.md` documents interpretation and the manual V12 correction; `reference/provenance.md` and `reference/scoring.md` are the two independent reviews of the historical study, not reviews of v3. `reference/runs/` contains the original scoring and token records as inert JSON/JSONL; only the author's local scratch-directory prefix in the archived multi-turn tool logs was replaced by `<REFERENCE_SCRATCH>/`. Token records were not rewritten.

## B. Replay the published checkpoint on Apple Silicon

Use macOS on Apple Silicon with about 18 GiB or more unified memory (tested platform: M3 Pro, 18 GiB, macOS 15.7.7). Have `uv`, CPython **3.12.13**, and `$HOME` or a workspace with sufficient space. Plan for at least **32 GiB free** for a fresh download, environment, and headroom; the checkpoint itself is ~22.7 GB. Exact software and weights are pinned. No API keys or scratch data from the original study are required. Network is needed for setup only (Python, wheels, public Hugging Face files). The GitHub fixture sources are already included and checksummed. Use a plain local study directory, not a shared or system directory.

```sh
uv python install 3.12.13       # only if not already installed
bash prepare.sh                  # fresh .venv, hash-locked wheels, pinned release download
.venv/bin/python run_replay.py  # two fresh processes per suite, sequenced
```

If you already have a copy of this exact release, use **`bash prepare.sh --model-dir /path/to/checkpoint`** to verify and reuse it without writing or copying weights. The release pin is Hugging Face `parkingsoman/Qwen4-35B-A3B-5.9B-Reasoning-Core-MLX@5b39047f897f55256877fd3b2c8127516fe4d198`; verify all 21 entries before use. The fixture/source pin is `ParkingSoman/Cale_Experimentation@a2c0a5f1e4fbc1ad5eaf836d8ae57fe6aa14ee4d`; see `suite-sources.sha256` and `upstream/LICENSE`. `prepare.sh` refuses to overwrite an environment. For another attempt, use another extraction or a fresh replay output directory, not an overwritten log. If a download is interrupted after installation, preserve the partial download and either restart preparation in a fresh directory or resume `fetch_release.py` in place with the prepared Python before repeating independent checks; do not count an incomplete download as verified.

The run saves fresh process/load provenance, runtime versions and installed-file hashes, prompts, token IDs, stops, tool interactions, grades, and one status line per part. Each part is bounded to at most 45 minutes. Default outputs are in `replay-output/`, with a side-by-side `comparison.json`. To run a small subset choose `--suite short`, or specify `--output NEW_DIRECTORY` to keep another run separate. To re-audit already recorded outputs without running them: `python3 audit.py --runs replay-output`.

### What v3 fixes, and what counts as a match

- The historical v1 arenas failed on a mixed QSA cache type. The v2 cache amendment is integrated, with synthetic row-state parity checks for four cases. The two independent reviews then found the upstream X2 grader could invoke a local subprocess outside the wrapper. **V3 guards both tool dispatch and every live grader entrypoint**; local imports of `subprocess.run` resolve to the mediated path. Direct `Popen`, changed fixture cwd, outside-fixture data access and network use are blocked by the tested boundary. A benign fixture is tested against the **actual X2 verifier**, using the configured Python and macOS sandbox, before either arena can score. If containment fails, stop. Historical executable runners/regrader are not shipped in this kit. Review the sandbox boundary before using unfamiliar or modified fixtures; this is not a general-purpose sandbox guarantee.
- Same case suites, prompts, decoding settings, token budgets and original auto-graders. The confirmed V12 false-positive is recorded as a separate manual correction, not silently replaced in the historical scoreboard or the replay auto-grader. The sandbox hardening can change tool outcomes; v3 is a distinct protocol. Record any differences rather than selecting the best run or forcing a reference score.
- Compare **per-case verdicts**, **turn token/stop records**, and **recovery counters** separately. Equal totals do not guarantee the same cases, correct answers, or generation. The archive already shows matching auto-verdicts but different arena turn sequences across two runs. Runtime and performance figures are contextual; the M5 Max claim and undocumented historical 11/12 command are not reproduced by this kit.

No large weights or Python environment are bundled. The replay re-fetches only the author’s release when needed, uses hash-locked wheels, and fingerprints the local installation so it cannot silently drift between preparation and replay. Snapshots document one execution environment; matching wheel locks is not proof of identical macOS/Metal binaries on another machine.
