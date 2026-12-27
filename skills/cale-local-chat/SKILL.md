---
name: cale-local-chat
description: Prepare the published Cale Raw32K 3B or R2 5.90B checkpoint on a fresh Apple Silicon Mac, host a private local MLX endpoint, and smoke-test it with an isolated text-only Pi client.
---

# Run one published checkpoint locally

This is an operator procedure for an agent, not an instruction to install anything on discovery. Read it directly even if Pi is not installed. Use the **published** checkpoint the operator selects, not the other arm, the CUDA reconstruction, a generic MLX loader, or a cloud provider. Never download the 35B parent weights. Do not modify the frozen study kits. Chat is not a benchmark or a sandbox for running model-generated programs.

## 1. Check before installing

- Confirm `uname -sm` is `Darwin arm64` and MLX can use Metal. Reference host: M3 Pro, 18 GiB unified memory. Stop on Intel, Linux or a remote compute/login host: these instructions do not target those environments.
- Run `sysctl -n hw.memsize`, `df -h .` **on the intended volume**, and `command -v git curl shasum uv node npm pi` (missing commands are expected). Ask before installing system software, using sudo, downloading multi-GB artifacts, or touching an existing setup. Never free space automatically. Allow 32 GiB free for fresh 5.90B or 12 GiB for 3B, plus space for system tools. Avoid benchmarking concurrently. Prefer a verified existing model over another download.
- Use a trusted, private, operator-owned workspace and trusted `PATH`. Inspect scripts before execution. Use no secrets, personal files, API keys, or Hugging Face login. Checksums identify files; they do not make arbitrary code safe. If the pinned code or deps cannot be obtained, stop; do not substitute other revisions.

## 2. Bootstrap a bare Mac

1. If Git is absent or the Apple developer tools shim prompts for installation, have the operator run `xcode-select --install` and complete Apple's dialog. Verify `git --version`, `curl --version`, and `command -v shasum openssl`. macOS supplies Bash and these basic utilities.
2. If `node` **or npm** is missing, install a supported **arm64 Node.js LTS** from [nodejs.org](https://nodejs.org/en/download) using its official macOS installer (includes npm). Have the operator approve installer prompts. `node --version` must be **22.19 or newer**; verify `npm --version` too. Do not assume Homebrew, nvm, npm, or Pi exists.
3. If `uv` is missing, use the [official uv installation guide](https://docs.astral.sh/uv/getting-started/installation/) for the macOS ARM64 standalone binary; verify the release checksum, place it in a user-owned bin directory and add that directory to `PATH`. With existing Homebrew and permission, `brew install uv` is another option. `uv python install 3.12.13` supplies Python; no system Python or global pip install needed.
4. If `pi --version` isn't exactly `1.6.0`, use an isolated user prefix, **not sudo**, not the unrelated npm package named `pi`:

   ```bash
   prefix="$HOME/.local/cale-pi-1.6.0"
   npm install --prefix "$prefix" --ignore-scripts --no-audit --no-fund @earendil-works/pi-coding-agent@1.6.0
   export PATH="$prefix/node_modules/.bin:$PATH"
   pi --version     # 1.6.0; keep this PATH for chat
   ```

5. From the approved workspace, `git clone https://github.com/wangsen992/cale-reproduction.git` if needed. In the clone use `export REPO="$(git rev-parse --show-toplevel)"; export SKILL="$REPO/skills/cale-local-chat"`. Record `git -C "$REPO" rev-parse HEAD`. Use absolute paths for `WORK` below. No global Pi skill installation is required.

## 3. Prepare exactly one arm

**5.90B R2** — use the validated release kit, its hash-locked runtime, and the author's runner (SSD-mapped PLE required). From a clean clone:

```bash
export WORK="$HOME/cale-r2-chat"    # choose a NEW directory on the approved volume
mkdir -m 700 "$WORK" && cp -R "$REPO/studies/published-5.9b-mac/." "$WORK/"
(cd "$WORK" && bash prepare.sh)     # or: bash prepare.sh --model-dir /absolute/existing/release
```

Run only one `prepare.sh` form. Stop on any failure; preserve partial files for diagnosis. An already prepared kit with `model/` and `.venv/` can be used directly as `WORK`. Release revision `5b39047f897f55256877fd3b2c8127516fe4d198`; verify against `published-release.SHA256SUMS`, not a checksum file supplied by an unknown model directory.

**Published 3B Raw32K** — use the research MLX runtime, tokenizer mapping and corresponding manifest, **not** R2's `run.py`:

```bash
export WORK="$HOME/cale-raw32k-chat"    # must not exist
bash "$SKILL/prepare-3b.sh" "$WORK"
```

The helper fetches only the pinned sparse evaluator sources, published checkpoint + manifest, and five tokenizer files; checks hashes before accepting each download. Python dependencies are version-pinned by `mlx.lock`, not wheel-hash-locked. For reuse, point `WORK` at a trusted directory containing `mlx-env/`, clean pinned `upstream/`, `model/` and `tokenizer-compat/` as in [the 3B replay contract](../../studies/published-3b-mac/REPLAY.md); do not overwrite existing inputs. Both arms recheck model input hashes before hosting.

## 4. Host and test, without granting the model tools

```bash
arm=5.9b  # or 3b, matching WORK
bash "$SKILL/chat.sh" "$arm" "$WORK" 'What is 2 + 2? Reply with only the number.'
# Then, if the operator wants interactive chat:
bash "$SKILL/chat.sh" "$arm" "$WORK"
```

The wrapper starts one local MLX server on a random **127.0.0.1** port with an ephemeral bearer key and starts Pi with its own temporary agent directory pointing at that endpoint. No login, persistent `models.json`, global extensions, MCP, tools, session history, or parent model is needed. Requests are text-only; the adapter ignores Pi wrapper system messages and uses reasoning-off greedy decoding. It buffers a reply and returns it as one chunk; it is not token-by-token streaming. Context cap: 8,192 tokens including reply; reply cap: 512. End with `/quit` or Ctrl-C; the wrapper stops the server and removes its own temporary directory. Never expose the port via a tunnel/LAN, switch providers, execute generated text, or enter shell escapes, `@file` references or untrusted slash commands. Offline flags suppress network use by convention; they are not OS isolation. Use an OS-isolated account/host for a stronger boundary.

**Acceptance:** record selected arm, revision, hash-check outcome, `pi --version`, actual reply, and whether the command returned normally. An answer of `4` is an end-to-end sanity check, not proof of reasoning. A wrong, repetitive or capped reply is still a possible model outcome: report it without score-driven retries. An import error, timeout, hash mismatch, port/auth failure or out-of-memory error is *not* a model score. Stop, report the stage, and do not silently fall back. For benchmark comparisons use the corresponding study README and unchanged grader; this tool-free chat is not the multi-turn tool arena.
