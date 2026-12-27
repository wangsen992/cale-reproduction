# Published 3B Raw32K checkpoint: Mac benchmark replay

This study evaluates the **author's released weights**, not the [separately rebuilt checkpoint](../raw32k-build/README.md). The tested setup was an M3 Pro with the pinned Raw32K-compatible MLX evaluator. The README's PyTorch launch path failed; the MLX replay should not be treated as the same command or as an M5 performance replication.

- **[Results and limitations](RESULT.md)**: 2/6 on the core Socratic cases, bicycle fail; 0/13 memorized trivia leaks but zero clean abstentions; 0/72 published native-format trace cases (not a standalone recreation of the upstream 69-case screen). Two runs produced identical short-suite transcripts and native trace token sequences.
- **[Setup, replay, and verification](REPLAY.md)**: pin the public GitHub source, Hugging Face model and tokenizer, verify checksums, create fresh outputs, and run the compatible local tests.
- **Archived evidence**: `evidence/`; the pinned protocol and input files are separately hashed. Check the folder with `shasum -a 256 -c SHA256SUMS` before use.

The package does not execute generated code in the strict trace study. The weights and runtime environments are not checked into this repository.
