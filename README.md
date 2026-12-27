# Cale reasoning-core reproduction studies

Three independent checks of the [Cale reasoning-core prototypes](https://github.com/ParkingSoman/Cale_Experimentation). **Rebuilding a checkpoint** and **benchmarking the author's already-published weights** are different experiments. Each folder has its own protocol, inputs, results, and instructions. The repo hosts the study material; it does not redistribute either of the author's released checkpoints or contain the 35B parent.

| Study | What was tested | Main observation |
|---|---|---|
| [1. Rebuild the 3B Raw32K core](studies/raw32k-build/README.md) | Adapted extraction on Perlmutter, then isolated standalone CUDA evaluation | Matched the specified 36-layer size and ran without the parent. The frozen core scored **1/6**, bicycle fail; the packaged-checkpoint replay repeated the same 32 generations. This is not a byte-identical reconstruction of the author's original build. |
| [2. Replay the author's 3B checkpoint](studies/published-3b-mac/README.md) | Verified published weights, compatible MLX evaluator, two M3 Pro runs | **2/6 Socratic**, bicycle fail, **0/13** trivia leaks (none of the probes elicited clean abstention). **0/72** on the published native trace cases; not an independent rerun of the screened 69-case protocol. |
| [3. Replay the author's 5.90B checkpoint](studies/published-5.9b-mac/README.md) | Verified published weights, adapted MLX harness, independent evidence reviews and hardened v3 replay | Both hardened runs auto-scored **8/12 V1–V12**, **2/6 X1–X6**, **15/18 Micro18**, and **0/6** trivia leaks. Multi-turn outputs and some case verdicts differed. The known V12 false positive recurred; correcting just that item gives **8/12 and 7/12**. |

## Local text chat with Pi

For a fresh Apple Silicon Mac, follow the [agent skill: set up and test a published checkpoint](skills/cale-local-chat/SKILL.md). It covers bootstrapping without npm or Pi, verifying the 3B or 5.90B weights, and connecting a tool-free Pi session to a private loopback MLX server. This smoke test is separate from the frozen benchmark studies.

## Start here

- **To inspect results:** run `bash audit.sh` with Python 3.11+ to verify the distributed files and summarize archived results without a GPU, weights or network. A baseline score or a successful process exit is not proof of case-level or token-level parity.
- **To rerun:** start from a tagged clone, follow that study's setup, verify the external weights against the supplied digests, and write results to a fresh directory. The Apple Silicon studies benchmark the published checkpoint on an M3 Pro, not the original M5 setup. The first study's rebuild and reference replay target Perlmutter CUDA.
- **Checkpoints are separate downloads:** [adapted 3B reconstruction on Hugging Face, pinned revision](https://huggingface.co/wangsen992/cale-raw32k-3b-reconstruction/tree/003625b0b95e7330faecb9055d67da9501751529); the other study READMEs link to the original authors' pinned releases. The 5.90B checkpoint was not rebuilt.

Local tarballs are not required. See [publication notes](PUBLICATION-NOTES.md) for evidence handling and redistribution notices.
